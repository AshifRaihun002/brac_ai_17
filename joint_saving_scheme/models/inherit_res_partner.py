from odoo import models, fields, api, _
from datetime import timedelta


class JSSInheritAISP(models.Model):
    _inherit = 'res.partner'
    _description = 'Artificial Insemination Service Provider (AISP)'

    eligible_for_jss = fields.Boolean(string='Eligible for Joint Saving Scheme', default=False,
                                      compute='_is_eligible_for_jss', store=True)
    total_jss_amount = fields.Integer(string='Total JSS Amount', compute='_compute_total_jss_amount', store=True)
    jss_start_date = fields.Datetime(string='JSS Start Date', readonly=True)

    def _is_eligible_for_jss(self):
        for record in self:
            if not record.eligible_for_jss or not record.is_aisp:
                sale_order = self.env['sale.order'].sudo()
                res_setting = self.env['res.config.settings'].sudo()
                if record.date_of_joining and (
                        record.date_of_joining - fields.datetime.utcnow() >= timedelta(days=365)):
                    record.eligible_for_jss = True
                else:
                    total_sales_quantity = sale_order.search([
                        ('partner_id', '=', record.id),
                    ]).mapped('order_line.product_uom_qty')
                    total_sales_amount = sum(total_sales_quantity)
                    if total_sales_amount >= res_setting.eligible_sales_quantity:
                        record.eligible_for_jss = True

    @api.depends('eligible_for_jss')
    def _compute_total_jss_amount(self):
        sale_order = self.env['sale.order'].sudo()
        for record in self:
            sale_orders = sale_order.search([('partner_id', '=', record.id)])
            total_brac_contribution = sum(sale_orders.mapped('brac_contribution_jss'))
            total_aisp_contribution = sum(sale_orders.mapped('aisp_contribution_jss'))
            record.total_jss_amount = total_brac_contribution + total_aisp_contribution
