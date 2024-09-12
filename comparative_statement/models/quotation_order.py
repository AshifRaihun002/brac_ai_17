from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class QuotationOrder(models.Model):
    _name = 'cs.quotation.order'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Quotation Order'

    name = fields.Char(
        string='Quotation ID',
        default=lambda self: _('New'),
        copy=False, readonly=True, tracking=True
    )
    vendor_id = fields.Many2one('res.partner', string='Vendor', required=True, tracking=True)
    partner_ref = fields.Char(string='Vendor Reference')
    rfq_id = fields.Many2one('request.for.quotation', string='Request For Quotation')
    expected_delivery_date = fields.Date(string='Expected Delivery Date', tracking=True)
    payment_terms = fields.Char(string='Payment Terms')
    position = fields.Char(string='Position', tracking=True)
    cs_lines = fields.Many2one('comparative.statement', string='CS')
    qo_vender_ids = fields.One2many(
        'cs.quotation.order.vendor', 'cs_quotation_order_ids', string='Quotation Order Vendor'
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),
        ('done', "Approved"),
        ('cancel', 'Cancel'),
    ], default='draft', string='State', tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        """ Create a sequence for the quotation model """
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('cs.quotation.order')
        return super(QuotationOrder, self).create(vals_list)

    def write(self, vals):
        if self.state == 'done':
            raise ValidationError("You can't delete Approved Quotation order")
        return super(QuotationOrder, self).write(vals)

    def confirm(self):
        for record in self:
            record.state = 'confirm'

    def approved(self):
        for record in self:
            record.state = 'done'

    def cancel(self):
        for record in self:
            record.state = 'cancel'



