from odoo import api, fields, models, _
from datetime import datetime, timedelta, date
from odoo.exceptions import UserError


class EmbryoTransferLine(models.Model):
    _name = 'embryo.transfer.line'
    _description = 'Embryo Transfer Line'

    date = fields.Date(string="Date", required=True, help="Date of the Task")
    product_id = fields.Many2one('product.product', string='Hormone', help="Hormone used for ET")
    type = fields.Selection([('hormone', 'Hormone Push'), ('embryo', 'Embryo Transfer'), ('pregnancy', 'Pregnancy Test'), ('delivery', 'Delivery')], string="Type")
    embryo_product_id = fields.Many2one('product.product', string='Embryo', help="Embryo used for ET")
    day_no = fields.Integer(string="Day No", help="Day No of the Task")
    heat_check = fields.Selection([('positive', 'Positive'), ('negative', 'Negative')], string="Heat Check")
    selection_status = fields.Selection([('accepted', 'Accepted'), ('rejected', 'Rejected')], string="Selection Status",
                                        help="Selection Status of the Bull Mother")
    transfer_status = fields.Selection([('yes', 'Yes'), ('no', 'No')], string="Transfer Status",
                                       help="Embryo Transfer Status")
    pregnancy_result = fields.Selection([('positive', 'Positive'), ('negative', 'Negative')], string="Pregnancy Result",
                                        help="Result of the Test Pregnancy")
    expected_delivery_date = fields.Date(string="Expected Delivery Date", compute="_compute_expected_delivery_date",
                                         store=True, help="Expected Delivery Date of the Animal")
    actual_delivery_date = fields.Date(string="Actual Delivery Date", help="Actual Delivery Date of the Animal")
    ultrasound_result = fields.Text(string="Ultrasound Result")
    embryo_transfer_id = fields.Many2one('embryo.transfer', string="Embryo Transfer", index=True, ondelete='cascade')
    remarks = fields.Text(string="Remarks")
    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company)
    picking_id = fields.Many2one('stock.picking', 'Transfer', readonly=True)

    @api.onchange('pregnancy_result')
    def _onchange_pregnancy_result(self):
        for rec in self:
            if rec.pregnancy_result == 'positive':
                rec.embryo_transfer_id.animal_id.state = 'pregnant'
            else:
                pass

    @api.depends('pregnancy_result', 'date')
    def _compute_expected_delivery_date(self):
        for rec in self:
            if rec.pregnancy_result == 'positive' and rec.date:
                rec.expected_delivery_date = rec.date + timedelta(days=280)
            else:
                rec.expected_delivery_date = False

    def _send_et_delivery_date_mail(self):
        template = self.env.ref('brac_animal_profile.et_delivery_email_template')
        future_date = fields.Date.today() + timedelta(days=15)
        delivery_mail_to_send = self.sudo().search(
            [("expected_delivery_date", "=", future_date), ("pregnancy_result", "=", "positive")])
        for record in delivery_mail_to_send:
            template.send_mail(record.id, force_send=True)

    def button_hormone_push_done(self):
        self.ensure_one()
        if self.picking_id:
            raise UserError(_('Already Hormone is moved out from stock!'))

        quant = self.env['stock.quant'].sudo().search([('product_id', '=', self.product_id.id), (
            'location_id', '=', self.embryo_transfer_id.bull_station_id.warehouse_id.lot_stock_id.id)], limit=1).quantity

        if quant < 1:
            raise UserError(_('Quantity is not enough in the stock!'))

        move_lines = [(0, 0, {
            'name': self.product_id.name,
            'product_id': self.product_id.id,
            'product_uom_qty': 1,
            'quantity': 1,
            'location_id': self.embryo_transfer_id.bull_station_id.warehouse_id.lot_stock_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search(
                [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1).id,
        })]

        picking_vals = {
            'location_id': self.embryo_transfer_id.bull_station_id.warehouse_id.lot_stock_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search(
                [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1).id,
            'picking_type_id': self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'internal'), ('warehouse_id', '=', self.embryo_transfer_id.bull_station_id.warehouse_id.id)],
                limit=1).id,
            'move_ids_without_package': move_lines,
            'origin': f"Hormone Push Ref - {self.embryo_transfer_id.name}",
            'scheduled_date': fields.Date.context_today(self),
        }

        picking = self.env['stock.picking'].sudo().create(picking_vals)

        picking.sudo().button_validate()

        self.picking_id = picking.id
        self.embryo_transfer_id.message_post(body=_(
            f"Hormone is Moved out from Stock. Done by {self.env.user.name}. Reference {self.picking_id.name}"
        ))

    def button_embryo_transfer_done(self):
        self.ensure_one()
        if self.picking_id:
            raise UserError(_('Already Embryo is moved out from stock!'))

        quant = self.env['stock.quant'].sudo().search([('product_id', '=', self.embryo_product_id.id), (
            'location_id', '=', self.embryo_transfer_id.bull_station_id.warehouse_id.lot_stock_id.id)],
                                                      limit=1).quantity

        if quant < 1:
            raise UserError(_('Quantity is not enough in the stock!'))

        move_lines = [(0, 0, {
            'name': self.embryo_product_id.name,
            'product_id': self.embryo_product_id.id,
            'product_uom_qty': 1,
            'quantity': 1,
            'location_id': self.embryo_transfer_id.bull_station_id.warehouse_id.lot_stock_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search(
                [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1).id,
        })]

        picking_vals = {
            'location_id': self.embryo_transfer_id.bull_station_id.warehouse_id.lot_stock_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search(
                [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1).id,
            'picking_type_id': self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'internal'),
                 ('warehouse_id', '=', self.embryo_transfer_id.bull_station_id.warehouse_id.id)],
                limit=1).id,
            'move_ids_without_package': move_lines,
            'origin': f"Hormone Push Ref - {self.embryo_transfer_id.name}",
            'scheduled_date': fields.Date.context_today(self),
        }

        picking = self.env['stock.picking'].sudo().create(picking_vals)

        picking.sudo().button_validate()

        self.picking_id = picking.id
        self.embryo_transfer_id.message_post(body=_(
            f"Embryo is Moved out from Stock. Done by {self.env.user.name}. Reference {self.picking_id.name}"
        ))
