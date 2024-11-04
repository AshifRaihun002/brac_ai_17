from odoo import models, fields, api, _
from datetime import timedelta


class JSSInheritAISP(models.Model):
    _inherit = 'res.partner'
    _description = 'Artificial Insemination Service Provider (AISP)'
    total_insurance_amount = fields.Integer(string='Total Insurance Amount', compute='_compute_total_insurance_amount',
                                            store=True)

    @api.depends('is_aisp')
    def _compute_total_insurance_amount(self):
        sale_order = self.env['sale.order'].sudo()
        for record in self:
            sale_orders = sale_order.search([('partner_id', '=', record.id), ('state', 'not in', ['cancel', 'draft'])])
            total_brac_contribution = sum(sale_orders.mapped('aisp_insurance_amount'))
            total_aisp_contribution = sum(sale_orders.mapped('brac_insurance_amount'))
            record.total_insurance_amount = total_brac_contribution + total_aisp_contribution
