from odoo import api, fields, models


class FrameworkAgreementExt(models.Model):
    _inherit = 'framework.agreement'

    quotation_order_id = fields.Many2one('cs.quotation.order')


class FrameworkAgreementLineExt(models.Model):
    _inherit = 'framework.agreement.line'

    qo_id = fields.Many2one('cs.quotation.order', string='Quotation Order')
    qo_line_id = fields.Many2one('cs.quotation.order.vendor', string='Quotation Order Vendor')

