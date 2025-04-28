from odoo import api, fields, models, _
from datetime import timedelta, date
from odoo.exceptions import UserError


class VaccinationSchedule(models.Model):
    _name = 'vaccination.schedule'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Vaccination Schedule'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    vaccination_due_date = fields.Date(string="Vaccination Expected Date", required=True, tracking=True)
    date = fields.Date(string="Vaccination Actual Date", required=True, tracking=True)
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True, tracking=True)
    bull_station_warehouse_id = fields.Many2one('stock.warehouse',
                                                related='bull_station_id.warehouse_id',
                                                string="Bull Station Warehouse")
    location_id = fields.Many2one('stock.location', string='Location',
                                  domain="[('usage', '=', 'internal'), ('warehouse_id', '=', bull_station_warehouse_id)]")
    adjustment_location_id = fields.Many2one('stock.location', string='Adjustment Location')
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True, tracking=True)
    animal_stage = fields.Selection(related='animal_id.state', string="Current Stage of the Animal", store=True)
    product_id = fields.Many2one('product.product', string="Vaccine Name", tracking=True)
    attachment = fields.Binary(string="Attachment",
                               help="Upload a file, document, or picture", tracking=True)
    remarks = fields.Text(string="Remarks")
    next_vaccination_date = fields.Date(string="Next Vaccination Date", help="Next Vaccination Date of the Animal",
                                        tracking=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True, tracking=True,
                                 default=lambda self: self.env.company)
    picking_id = fields.Many2one('stock.picking', string='Stock Picking Reference')
    user_id = fields.Many2one('res.users', string='Done By', default=lambda self: self.env.user)
    state = fields.Selection([('draft', 'Draft'), ('done', 'Confirm')], string='State', default='draft',
                             tracking=True, readonly=True)
    doses = fields.Integer(string="Doses", default=1, tracking=True, help="Doses of the Medicine")
    stock_move_id = fields.Many2one('stock.move', string="Stock Move Reference")
    account_move_id = fields.Many2one('account.move', string="Account Move")
    accounting_date = fields.Date(string="Accounting Date", tracking=True)

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("vaccination.schedule")
        values['name'] = sequence

        res = super(VaccinationSchedule, self).create(values)
        return res

    def _send_next_vaccination_date_mail(self):
        future_date = fields.Date.today() + timedelta(days=15)
        mail_template = self.env.ref('brac_animal_profile.vaccination_email_template')
        vaccination_mail_to_send = self.sudo().search(
            [("next_vaccination_date", "=", future_date)])
        for record in vaccination_mail_to_send:
            mail_template.send_mail(record.id, force_send=True)

    def button_vaccination_done(self):
        self.ensure_one()
        if self.picking_id:
            raise UserError(_('Already Vaccination is done for this record!'))

        if not self.accounting_date:
            raise UserError(_('Please set an accounting date!'))

        quant = self.env['stock.quant'].sudo().search([('product_id', '=', self.product_id.id), (
            'location_id', '=', self.location_id.id)], limit=1).quantity

        if quant < self.doses:
            raise UserError(_('Quantity is not enough in the stock!'))

        move_lines = [(0, 0, {
            'name': self.product_id.name,
            'product_id': self.product_id.id,
            'product_uom_qty': self.doses,
            'quantity': self.doses,
            'location_id': self.location_id.id,
            'location_dest_id': self.adjustment_location_id.id,
            'vaccination_id': self.id
        })]

        picking_vals = {
            'location_id': self.location_id.id,
            'location_dest_id': self.adjustment_location_id.id,
            'picking_type_id': self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'internal'), ('warehouse_id', '=', self.animal_id.bull_station_id.warehouse_id.id)],
                limit=1).id,
            'move_ids_without_package': move_lines,
            'origin': f"Vaccination Ref - {self.name}",
            'scheduled_date': self.accounting_date
        }

        picking = self.env['stock.picking'].sudo().create(picking_vals)

        picking.sudo().button_validate()

        # self._set_accounting_date(picking)

        move = self.env['stock.move'].sudo().search([('vaccination_id', '=', self.id)], limit=1)
        self.stock_move_id = move.id

        self.picking_id = picking.id
        self.user_id = self.env.user.id
        self.message_post(body=_(
            f"Vaccination done by {self.env.user.name} and vaccine {self.product_id.display_name} is moved out from "
            f"stock. Reference {self.picking_id.name}"
        ))

        self.action_post_journal_entry()

    def action_post_journal_entry(self):
        account_moves = self.env['account.move'].sudo().search([
            ("stock_move_id", "=", self.stock_move_id.id),
            ("state", "=", "posted"),
        ])
        # Filter account.move related to the stock_move_id of this line
        account_move = account_moves.filtered(lambda m: m.stock_move_id == self.stock_move_id)

        if account_move:
            # Copy the account move to create a new journal entry
            new_move = account_move.copy({
                "name": "/",
                "date": self.accounting_date,
                "ref": self.name,
                "vaccination_id": self.id,
            })

            # Update accounts for the new move
            credit_acc = account_move.line_ids.filtered(lambda line: line.debit > 0).account_id

            for line in new_move.line_ids:
                if line.credit > 0:
                    line.account_id = credit_acc.id
                    line.analytic_distribution = {self.bull_station_id.analytic_account_id.id: 100}
                else:
                    product = self.product_id
                    expense_account = product.property_account_expense_id or \
                                      product.categ_id.property_account_expense_categ_id
                    line.account_id = expense_account.id
                    line.analytic_distribution = {self.bull_station_id.analytic_account_id.id: 100}

            # Assign the newly created move to the corresponding feed delivery line
            self.account_move_id = new_move.id
            new_move.action_post()

    # def _set_accounting_date(self, picking):
    #     for move in picking.move_ids_wothout_package:
    #         account_move = self.env['account.move'].sudo().search([('stock_move_id', '=', move.id)], limit=1)
    #         if account_move:
    #             account_move.sudo().write({'date': self.accounting_date})

    def button_confirm(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'done'

    def action_confirm(self):
        for rec in self:
            rec.button_confirm()

    def action_open_stock_picking(self):
        self.ensure_one()
        picking = self.picking_id
        return {
            'name': _('Stock Picking'),
            'type': 'ir.actions.act_window',
            'res_model': 'stock.picking',
            'res_id': picking.id,
            'view_mode': 'form',
        }


class AccountMove(models.Model):
    _inherit = 'account.move'

    vaccination_id = fields.Many2one('vaccination.schedule', string="Vaccination Ref")