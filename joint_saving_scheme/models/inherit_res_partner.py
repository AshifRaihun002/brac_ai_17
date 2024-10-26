from odoo import models, fields, api, _
from datetime import timedelta


class JSSInheritAISP(models.Model):
    _inherit = 'res.partner'
    _description = 'Artificial Insemination Service Provider (AISP)'

    eligible_for_jss = fields.Boolean(string='Eligible for Joint Saving Scheme', compute='_compute_eligible_for_jss',
                                      default=False)
    opening_jss_amount = fields.Float(string='Opening JSS Amount')
    total_jss_by_aisp = fields.Integer(string='Total JSS by AISP')
    total_jss_by_brac = fields.Integer(string='Total JSS by BRAC')
    total_jss_amount = fields.Integer(string='Total JSS Amount')
    jss_start_date = fields.Datetime(string='JSS Start Date', readonly=True)

    @api.depends('is_aisp')
    def _compute_eligible_for_jss(self):
        for rec in self:
            rec.eligible_for_jss = False
            rec.total_jss_by_aisp = 0
            rec.total_jss_by_brac = 0
            rec.total_jss_amount = 0
            if not rec.is_aisp:
                continue
            sale_order = self.env['sale.order'].sudo()
            eligible_years = self.env['ir.config_parameter'].sudo().get_param(
                'joint_saving_scheme.eligible_years')
            eligible_sales_qty = self.env['ir.config_parameter'].sudo().get_param(
                'joint_saving_scheme.eligible_sales_quantity')
            total_years = rec._calculate_total_years()
            orders = sale_order.search([
                ('partner_id', '=', rec.id),
            ])
            total_sales_quantity = orders.mapped('order_line.product_uom_qty')
            total_sales_amount = sum(total_sales_quantity)

            if total_years >= int(eligible_years) and total_sales_amount >= int(eligible_sales_qty):
                if not rec.jss_start_date:
                    rec.jss_start_date = fields.Date.today()
                rec.eligible_for_jss = True
                total_contribution_aisp = sum(orders.mapped('aisp_contribution_jss'))
                total_contribution_brac = sum(orders.mapped('brac_contribution_jss'))
                rec.total_jss_by_aisp = total_contribution_aisp
                rec.total_jss_by_brac = total_contribution_brac
                rec.total_jss_amount = total_contribution_aisp + total_contribution_brac




    def _calculate_total_years(self):
        if self.date_of_joining:
            join_date = fields.Date.from_string(self.date_of_joining)
            current_date = fields.Date.today()
            total_years = current_date.year - join_date.year - (
                    (current_date.month, current_date.day) < (join_date.month, join_date.day))
            return total_years
        return 0

    @api.depends('eligible_for_jss', 'opening_jss_amount')
    def _compute_total_jss_amount(self):
        sale_order = self.env['sale.order'].sudo()
        for record in self:
            sale_orders = sale_order.search([('partner_id', '=', record.id), ('state', 'not in', ['cancel', 'draft'])])
            total_brac_contribution = sum(sale_orders.mapped('brac_contribution_jss'))
            total_aisp_contribution = sum(sale_orders.mapped('aisp_contribution_jss'))
            record.total_jss_amount = total_brac_contribution + total_aisp_contribution + record.opening_jss_amount
