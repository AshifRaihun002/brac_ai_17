from odoo import api, fields, models


class LoanOrderLine(models.Model):
    _name = 'loan.order.line'
    _description = 'Loan Order Line'

    aisp_loan_id = fields.Many2one('aisp.loan')
    product_id = fields.Many2one('product.product', 'Item')
    product_qty = fields.Float('Quantity', digits='Product Unit of Measure', default=0.0, store=True, readonly=False,
                               required=True)
    product_uom_id = fields.Many2one('uom.uom', 'UoM', store=True, readonly=False)
    price_unit = fields.Float(string="Unit Price", digits='Product Price', compute='_compute_subtotal', store=True,
                              readonly=True)
    price_subtotal = fields.Float(string="Subtotal", compute='_compute_subtotal', store=True)

    @api.depends('product_qty', 'price_unit')
    def _compute_subtotal(self):
        for rec in self:
            rec.price_unit = rec.product_id.list_price
            rec.price_subtotal = rec.product_qty * rec.price_unit

    @api.onchange('product_id')
    def onchange_product_id(self):
        for rec in self:
            rec.product_uom_id = rec.product_id.uom_id.id if rec.product_id else False
