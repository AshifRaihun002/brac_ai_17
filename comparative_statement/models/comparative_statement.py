from odoo import api, fields, models, _


class ComparativeStatement(models.Model):
    _name = 'comparative.statement'
    _description = 'Comparative Statement'

    def _default_example_date(self):
        return self._context.get('date') or fields.Date.today()

    name = fields.Char(
        string='Comparative Statement ID',
        default=lambda self: _('New'),
        copy=False, readonly=True
    )
    request_by_id = fields.Many2one('res.users', string="Request By", default=lambda self: self.env.user)
    date = fields.Date(string='Date', default=_default_example_date, store=True)
    product_id = fields.Many2one('product.product', string='Product')
    quotation_ids = fields.One2many('cs.quotation.order', 'cs_lines', string='Quotation Order')
    lowest_price = fields.Float(string='Lowest Price')
    lowest_bidder = fields.Many2one('res.partner', string='Lowest Bidder')
    lowest_price_ref = fields.Char(string='Lowest Price Ref')

    @api.model_create_multi
    def create(self, vals_list):
        """ Create a sequence for the student model """
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('comparative.statement')
        return super(ComparativeStatement, self).create(vals_list)
