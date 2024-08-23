from odoo import api, fields, models, _


class QuotationOrder(models.Model):
    _name = 'cs.quotation.order'
    _description = 'Quotation Order'

    name = fields.Char(
        string='Quotation ID',
        default=lambda self: _('New'),
        copy=False, readonly=True
    )
    vendor_id = fields.Many2one('res.partner', string='Vendor', required=True)
    product_id = fields.Many2one('product.product', string='Product')
    partner_ref = fields.Char(string='Vendor Reference')
    status = fields.Selection(
        [('rfq', 'RFQ'), ('purchase_order', 'Purchase Order')],
        string="Quotation Status", required=True, default='rfq'
    )
    expected_date = fields.Date(string='Expected Date')
    product_qty = fields.Float(string='Quantity', digits='Product Unit of Measure', required=True)
    unit_of_measure = fields.Many2one('uom.uom', string='Unit of Measure')
    price_unit = fields.Float(string='Unit Price', required=True)
    taxes_id = fields.Many2many('account.tax', string='Taxes')
    price_subtotal = fields.Float(string='Subtotal', readonly=True)
    payment_terms = fields.Char(string='Payment Terms')
    vat_and_ait = fields.Selection(
        [('included', 'Included'), ('excluded', 'Excluded')], default='excluded', string='VAT & AIT'
    )
    position = fields.Char(string='Position')
    price_with_tax = fields.Float(string='Price with Tax', readonly=True)
    cs_lines = fields.Many2one('comparative.statement', string='CS')

    @api.model_create_multi
    def create(self, vals_list):
        """ Create a sequence for the quotation model """
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('cs.quotation.order')
        return super(QuotationOrder, self).create(vals_list)

    @api.onchange('product_qty', 'unit_of_measure', 'price_unit')
    def _compute_amount(self):
        self.price_subtotal = self.product_qty * self.price_unit

    @api.onchange('product_qty', 'unit_of_measure', 'price_unit', 'vat_and_ait')
    def _compute_amount_with_tax(self):
        self.price_with_tax = self.price_subtotal+self.price_subtotal*self.taxes_id.amount
