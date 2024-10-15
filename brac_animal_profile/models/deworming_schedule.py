from email.policy import default

from odoo import api, fields, models, _
from datetime import timedelta, date
from odoo.exceptions import UserError


class DewormingSchedule(models.Model):
    _name = 'deworming.schedule'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Deworming Schedule'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    date = fields.Date(string="Deworming Date", required=True, tracking=True)
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True, tracking=True)
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True, tracking=True)
    animal_stage = fields.Selection(related='animal_id.state', string="Current Stage of the Animal", store=True)
    product_id = fields.Many2one('product.product', string="Medicine Name", tracking=True)
    attachment = fields.Binary(string="Attachment",
                               help="Upload a file, document, or picture", tracking=True)
    remarks = fields.Text(string="Remarks")
    next_deworming_date = fields.Date(string="Next Deworming Date", help="Next Deworming Date of the Animal",
                                      tracking=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True, tracking=True,
                                 default=lambda self: self.env.company)
    picking_id = fields.Many2one('stock.picking', string='Picking Reference')
    user_id = fields.Many2one('res.users', string='Done By', default=lambda self: self.env.user)
    state = fields.Selection([('draft', 'Draft'), ('done', 'Done')], string='State', default='draft',
                             tracking=True, readonly=True)
    doses = fields.Integer(string="Doses", default=1, tracking=True, help="Doses of the Medicine")

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("deworming.schedule")
        values['name'] = sequence

        res = super(DewormingSchedule, self).create(values)
        return res

    def _send_next_deworming_date_mail(self):
        future_date = fields.Date.today() + timedelta(days=15)
        mail_template = self.env.ref('brac_animal_profile.deworming_email_template')
        deworming_mail_to_send = self.sudo().search(
            [("next_deworming_date", "=", future_date)])
        for record in deworming_mail_to_send:
            mail_template.send_mail(record.id, force_send=True)

    def button_deworming_done(self):
        self.ensure_one()
        if self.picking_id:
            raise UserError(_('Already Deworming is done for this record!'))

        quant = self.env['stock.quant'].sudo().search([('product_id', '=', self.product_id.id), (
        'location_id', '=', self.bull_station_id.warehouse_id.lot_stock_id.id)], limit=1).quantity

        if quant < self.doses:
            raise UserError(_('Quantity is not enough in the stock!'))

        move_lines = [(0, 0, {
            'name': self.product_id.name,
            'product_id': self.product_id.id,
            'product_uom_qty': self.doses,
            'quantity': self.doses,
            'location_id': self.animal_id.bull_station_id.warehouse_id.lot_stock_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search(
                [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1).id,
        })]

        picking_vals = {
            'location_id': self.animal_id.bull_station_id.warehouse_id.lot_stock_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search(
                [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1).id,
            'picking_type_id': self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'internal'), ('warehouse_id', '=', self.animal_id.bull_station_id.warehouse_id.id)],
                limit=1).id,
            'move_ids_without_package': move_lines,
            'origin': f"Vaccination Ref - {self.name}",
            'scheduled_date': fields.Datetime.now(),
        }

        picking = self.env['stock.picking'].sudo().create(picking_vals)

        picking.sudo().button_validate()

        self.picking_id = picking.id
        self.message_post(body=_(
            f"Deworming done by {self.env.user.name} and medicine {self.product_id.display_name} is moved out from "
            f"stock. Reference {self.picking_id.name}"
        ))

    def button_confirm(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'done'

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
