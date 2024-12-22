from odoo import api, fields, models, _
from datetime import datetime, timedelta, date
from odoo.exceptions import UserError


class BreedingLine(models.Model):
    _name = 'breeding.line'
    _description = 'Breeding Line'

    date = fields.Datetime(string="Date & Time", required=True, help="Date and Time of the Task")
    type = fields.Selection([('natural', 'Natural'), ('ai', 'AI'), ('check_heat', 'Heat Check'),
                             ('test_pregnancy', 'Pregnancy Test'), ('medical_check', 'Medical Check-up'),
                             ('delivery', 'Delivery')], string="Type", help="Type of the task user is doing")
    heat_result = fields.Selection([('positive', 'Positive'), ('negative', 'Negative')], string="Heat Result",
                                   help="Result of the Check Heat")
    pregnancy_result = fields.Selection([('positive', 'Positive'), ('negative', 'Negative')], string="Pregnancy Result",
                                        help="Result of the Test Pregnancy")
    expected_delivery_date = fields.Date(string="Expected Delivery Date (+- 10)",
                                         compute="_compute_expected_delivery_date",
                                         store=True, help="Expected Delivery Date of the Animal")
    bull_station_warehouse_id = fields.Many2one('stock.warehouse', related='breeding_id.bull_station_id.warehouse_id',
                                                string="Bull Station Warehouse")
    actual_delivery_date = fields.Date(string="Actual Delivery Date", help="Actual Delivery Date of the Animal")
    remarks = fields.Text(string="Remarks")
    product_id = fields.Many2one('product.product', string="Straw/Semen", help="Straw/Semen used for AI")
    bull_id = fields.Many2one('animal.profile', string="Sire", help="Which Bull's Straw/Semen is used")
    sier_blood_percentage_id = fields.Many2one('blood.percentage', string="Genotype")
    straw_lot_id = fields.Many2one('stock.lot', string="Straw Lot")
    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company)
    breeding_id = fields.Many2one('animal.breeding', string="Breeding")
    is_mail_sent = fields.Boolean(string="Is Mail Sent", default=False)

    eligible_for_ai = fields.Boolean(string="Eligible for AI", default=False)
    calving_ease = fields.Selection([('normal', 'Normal'), ('dystocia', 'Dystocia'),
                                     ('c_section', 'C Section')], string="Calving Ease")
    picking_id = fields.Many2one('stock.picking', string="Picking")
    dry_phase_date = fields.Date(string="Dry Phase Date", help="Dry Phase Date of the Animal")
    birth_weight = fields.Float(string="Calf Birth Weight", help="Birth Weight of the Animal")
    gender = fields.Selection([('male', 'Male'), ('female', 'Female')], string="Calf Sex", help="Gender of the Animal")
    number_of_calves = fields.Integer(string="Number of Calves", help="Number of Calves born", default=1)
    location_id = fields.Many2one('stock.location', string="Location",
                                  domain="[('usage', '=', 'internal'), ('is_gene_bank_location', '=', True), ('warehouse_id', '=', bull_station_warehouse_id)]")
    straw_on_hand_qty = fields.Float(string="Straw on Hand", compute="_compute_straw_on_hand_qty", store=True)
    stock_move_id = fields.Many2one('stock.move', string="Stock Move")
    account_move_id = fields.Many2one('account.move', string="Account Move")

    @api.depends('location_id', 'product_id', 'straw_lot_id')
    def _compute_straw_on_hand_qty(self):
        for rec in self:
            rec.straw_on_hand_qty = self.env['stock.quant'].sudo()._get_available_quantity(rec.product_id,
                                                                                           rec.location_id,
                                                                                           lot_id=rec.straw_lot_id) if rec.location_id and rec.product_id else 0

    @api.constrains('number_of_calves')
    def _check_number_of_calves(self):
        for rec in self:
            if rec.type == 'delivery' and rec.number_of_calves <= 0:
                raise UserError(_("Number of Calves must be greater than 0!"))

    @api.onchange('pregnancy_result')
    def _onchange_pregnancy_result(self):
        for rec in self:
            if rec.pregnancy_result == 'positive':
                rec.breeding_id.animal_id.state = 'pregnant'
            else:
                pass

    @api.onchange('bull_id')
    def _onchange_bull_id(self):
        for rec in self:
            if rec.bull_id:
                rec.sier_blood_percentage_id = rec.bull_id.blood_percentage_id.id if rec.bull_id.blood_percentage_id else False
                rec.product_id = rec.bull_id.straw_product_id.id if rec.bull_id.straw_product_id else False
                rec.straw_lot_id = rec.bull_id.production_lot_id.id if rec.bull_id.production_lot_id else False
            else:
                rec.product_id = False
                rec.sier_blood_percentage_id = False
                rec.straw_lot_id = False

    @api.depends('pregnancy_result')
    def _compute_expected_delivery_date(self):
        for rec in self:
            if rec.pregnancy_result == 'positive':
                # Find the last 'ai' type breeding line for the animal
                last_ai = self.env['breeding.line'].sudo().search([
                    ('breeding_id', '=', rec.breeding_id.id),
                    ('type', '=', 'ai'),
                ], order='date desc', limit=1)

                # If there is a valid AI record, calculate the expected delivery date
                if last_ai:
                    if rec.breeding_id.animal_id.animal_type == 'bull_mother':
                        rec.expected_delivery_date = last_ai.date + timedelta(days=280)
                    elif rec.breeding_id.animal_id.animal_type == 'buck_mother':
                        rec.expected_delivery_date = last_ai.date + timedelta(days=150)
                else:
                    rec.expected_delivery_date = False
            else:
                rec.expected_delivery_date = False

    def _send_delivery_date_mail(self):
        template = self.env.ref('brac_animal_profile.breeding_email_template')
        future_date = fields.Date.today() + timedelta(days=15)
        delivery_mail_to_send = self.sudo().search(
            [("expected_delivery_date", "=", future_date), ("pregnancy_result", "=", "positive"),
             ("is_mail_sent", "=", False)])
        for record in delivery_mail_to_send:
            template.send_mail(record.id, force_send=True)
            record.write({'is_mail_sent': True})

    def _send_dry_phase_date_mail(self):
        template = self.env.ref('brac_animal_profile.dry_phase_email_template')
        future_date = fields.Date.today() + timedelta(days=15)
        dry_phase_mail_to_send = self.sudo().search(
            [("dry_phase_date", "=", future_date), ("pregnancy_result", "=", "positive"),
             ("is_mail_sent", "=", False)])
        for record in dry_phase_mail_to_send:
            template.send_mail(record.id, force_send=True)

    def button_ai_done(self):
        self.ensure_one()
        if self.picking_id:
            raise UserError(_('Already Straw is moved out from stock!'))

        quant = self.env['stock.quant'].sudo().search([('product_id', '=', self.product_id.id),
            ('location_id', '=', self.location_id.id),
            ('lot_id', '=', self.straw_lot_id.id)], limit=1).quantity

        if quant < 1:
            raise UserError(_('Quantity is not enough in the stock!'))

        move_lines = [(0, 0, {
            'product_id': self.product_id.id,
            'quantity': 1,
            'lot_id': self.straw_lot_id.id,
            'location_id': self.location_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search(
                [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1).id,
            'breeding_line_id': self.id,
            'breeding_id': self.breeding_id.id,
        })]

        picking_vals = {
            'location_id': self.location_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search(
                [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1).id,
            'picking_type_id': self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'internal'), ('warehouse_id', '=', self.breeding_id.bull_station_id.warehouse_id.id)],
                limit=1).id,
            'move_line_ids': move_lines,
            'origin': f"Breeding Ref - {self.breeding_id.name}",
            'scheduled_date': fields.Datetime.now()
        }

        picking = self.env['stock.picking'].sudo().create(picking_vals)

        picking.sudo().button_validate()

        move = self.env['stock.move.line'].sudo().search([('breeding_line_id', '=', self.id)], limit=1).move_id
        move.breeding_line_id = self.id
        move.breeding_id = self.breeding_id.id

        self.picking_id = picking.id
        self.stock_move_id = move.id
        self.breeding_id.message_post(body=_(
            f"Straw is Moved out from Stock. Done by {self.env.user.name}. Reference {self.picking_id.name}"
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
                "date": fields.Date.context_today(self),
                "ref": self.breeding_id.name,
                "breeding_id": self.breeding_id.id,
            })

            # Update accounts for the new move
            credit_acc = account_move.line_ids.filtered(lambda line: line.debit > 0).account_id

            for line in new_move.line_ids:
                if line.credit > 0:
                    line.account_id = credit_acc.id
                    line.analytic_distribution = {self.breeding_id.bull_station_id.analytic_account_id.id: 100}
                else:
                    product = self.product_id
                    expense_account = product.property_account_expense_id or \
                                      product.categ_id.property_account_expense_categ_id
                    line.account_id = expense_account.id
                    line.analytic_distribution = {self.breeding_id.bull_station_id.analytic_account_id.id: 100}

            # Assign the newly created move to the corresponding feed delivery line
            self.account_move_id = new_move.id
            new_move.action_post()

class AccountMove(models.Model):
    _inherit = 'account.move'

    breeding_id = fields.Many2one('breeding', string="Breeding")