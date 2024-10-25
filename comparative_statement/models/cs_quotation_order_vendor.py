from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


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
    price_subtotal = fields.Float(string='Subtotal')
    price_with_tax = fields.Float(string='Price with Tax')
    cs_quotation_order_ids = fields.Many2one('cs.quotation.order', string='Quotation Order')
    rfq_id = fields.Many2one('request.for.quotation', related='cs_quotation_order_ids.rfq_id')
    requisition_line_id = fields.Many2one('brac.purchase.requisition.line')
    status = fields.Selection([('responsive', 'Responsive'), ('non_responsive', "Non-Responsive")],
                              compute='_compute_status', string='Status')
    cs_status = fields.Selection([
        ('draft', "Draft"),
        ('approval_pending', "Approval Pending"),
        ('done', "Approved"),
        ('cancel', "Cancel"),
    ], sring='CS Status', compute='_compute_cs_status')

    is_award = fields.Boolean(
        string="Awarded",
        default=False
    )


    @api.constrains('price_unit')
    def _check_price(self):
        for rec in self:
            if rec.price_unit <= 0:
                raise ValidationError(_('Price must be greater than 0.'))

    def _compute_cs_status(self):
        for rec in self:
            cs_line = self.env['cs.quotation.line'].search([('qo_line', '=', rec.id), ('cs_id.state', '!=', 'cancel')])
            if cs_line:
                rec.cs_status = cs_line.cs_id.state
            else:
                rec.cs_status = None

    def _compute_status(self):
        for rec in self:
            cs_line = self.env['cs.quotation.line'].search([('qo_line', '=', rec.id), ('cs_id.state', '!=', 'cancel')])
            if cs_line:
                rec.status = cs_line.vendor_status
            else:
                rec.status = None

    # @api.constrains('requisition_line_id', 'price_unit', 'product_qty', 'price_subtotal')
    # def _check_requisition_amount(self):
    #     for rec in self:
    #         if rec.requisition_line_id:
    #             if rec.price_unit > rec.requisition_line_id.price_unit:
    #                 raise ValidationError(_(
    #                     'Quotation Order Unit price can not be bigger than Requisition unit price. Reference: {}'.format(
    #                         rec.product_id.display_name)))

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
