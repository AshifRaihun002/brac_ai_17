from odoo import api, fields, models, _


class QOVendor(models.Model):
    _name = 'cs.quotation.order.vendor'
    _description = 'Quotation Order Vendor'

    lot_number = fields.Char(string='Lot Number')
    lot_id = fields.Many2one('request.for.quotation.line', string='RFQ LOT', domain="""[('id', 'in', rfq_line_ids)]""")

    rfq_line_ids = fields.Binary(compute='compute_rfq_lines')
    product_id = fields.Many2one('product.product', string='Product')
    specification = fields.Text(string='Specification')
    product_qty = fields.Float(string='Quantity', digits='Product Unit of Measure', required=True)
    unit_of_measure = fields.Many2one('uom.uom', string='Unit of Measure')
    price_unit = fields.Float(string='Unit Price', required=True)
    vat_and_ait = fields.Selection(
        [('included', 'Included'), ('excluded', 'Excluded')], default='excluded', string='VAT & AIT'
    )
    tax_ids = fields.Many2many('account.tax', string='Tax')
    price_subtotal = fields.Float(string='Subtotal')
    price_with_tax = fields.Float(string='Price with Tax')
    cs_quotation_order_ids = fields.Many2one('cs.quotation.order', string='Quotation Order')
    rfq_id = fields.Many2one('request.for.quotation', related='cs_quotation_order_ids.rfq_id')
    requisition_line_id = fields.Many2one('brac.purchase.requisition.line')

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.lot_id.lot_number} - {rec.product_id.name}"

    @api.depends('rfq_id')
    def compute_rfq_lines(self):
        for rec in self:
            rec.rfq_line_ids = list(
                set(rec.rfq_id.line_ids.mapped('id')) -
                set(rec.cs_quotation_order_ids.qo_vender_ids.filtered(
                    lambda line: line.id != rec.id).mapped('lot_id.id'))
            )

    # @api.onchange('lot_id')
    # def onchange_lot_id(self):
    #
    #     for line in self:
    #         line.product_id = line.lot_id.product_id
    #         line.specification = line.lot_id.specification
    #         line.product_qty = line.lot_id.product_uom_qty
    #         line.unit_of_measure = line.lot_id.uom_id.id
    #         line.price_unit = line.lot_id.price_unit
    #         line.price_subtotal = line.product_qty * line.price_unit
    #         line.requisition_line_id = line.lot_id.requisition_line_id.id

    @api.onchange('price_unit')
    def onchange_price_subtotal(self):
        for line in self:
            line.price_subtotal = line.product_qty * line.price_unit
