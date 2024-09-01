from odoo import api, fields, models, _


class ComparativeStatement(models.Model):
    _name = 'comparative.statement'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Comparative Statement'

    def _default_example_date(self):
        return self._context.get('date') or fields.Date.today()

    name = fields.Char(
        string='Comparative Statement ID',
        default=lambda self: _('New'),
        copy=False, readonly=True
    )
    request_by_id = fields.Many2one('res.users', string="Request By", default=lambda self: self.env.user)
    date = fields.Date(string='Create Date', default=_default_example_date, store=True)
    product_id = fields.Many2one('product.product', string='Product')
    specification = fields.Text(string='Specification')
    product_qty = fields.Float(string='Quantity', digits='Product Unit of Measure', required=True)
    quotation_ids = fields.One2many('cs.quotation.line', 'cs_id', string='Quotation Order')
    lowest_price = fields.Float(string='Lowest Price')
    lowest_bidder = fields.Many2one('res.partner', string='Lowest Bidder')
    lowest_price_ref = fields.Char(string='Lowest Price Ref')
    rfq_id = fields.Many2one('request.for.quotation', string='Request For Quotation')

    rfq_line_id = fields.Many2one('request.for.quotation.line', string='RFQ LOT')

    @api.model_create_multi
    def create(self, vals_list):
        """ Create a sequence for the student model """
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('comparative.statement')
        return super(ComparativeStatement, self).create(vals_list)


class CSQuotationLine(models.Model):
    _name = 'cs.quotation.line'
    _description = 'CS Quotation Line'

    name = fields.Char(
        string='Quotation ID',
        default=lambda self: _('New'),
        copy=False, readonly=True, tracking=True
    )
    vendor_id = fields.Many2one('res.partner', string='Vendor', required=True, tracking=True)
    partner_ref = fields.Char(string='Vendor Reference')
    expected_delivery_date = fields.Date(string='Expected Delivery Date', tracking=True)
    payment_terms = fields.Char(string='Payment Terms')
    vat_and_ait = fields.Selection(
        [('included', 'Included'), ('excluded', 'Excluded')], default='excluded', string='VAT & AIT'
    )
    position = fields.Char(string='Position', tracking=True)
    price_unit = fields.Float(string='Unit Price', required=True)
    price_subtotal = fields.Float(string='Subtotal')
    cs_id = fields.Many2one('comparative.statement', string='CS')
    product_qty = fields.Float(string='quantity')
    qo_line = fields.Many2one(
        comodel_name='cs.quotation.order.vendor', string="RFQ Line", copy=True, auto_join=True
    )

