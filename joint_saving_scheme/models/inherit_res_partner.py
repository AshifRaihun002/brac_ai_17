from odoo import models, fields, api, _
from datetime import timedelta


class JSSInheritAISP(models.Model):
    _inherit = 'res.partner'

    eligible_for_jss = fields.Boolean(string='Eligible for Joint Saving Scheme', default=False, tracking=True)
    opening_jss_amount = fields.Float(string='Opening JSS Amount', tracking=True)
    jss_interest = fields.Float(string='JSS Interest Amount', tracking=True)
    total_jss_by_aisp = fields.Float(string='Total JSS by AISP', compute='_compute_total_jss_amount', store=True)
    total_jss_by_brac = fields.Float(string='Total JSS by BRAC', compute='_compute_total_jss_amount', store=True)
    total_jss_amount = fields.Float(string='Total JSS Amount', compute='_compute_total_jss_amount', store=True)
    jss_start_date = fields.Date(string='JSS Start Date')
    grand_total_jss = fields.Float(string='JSS Grand Total', compute='_compute_total_jss_amount', store=True)
    has_edit_permission = fields.Boolean(string='Has Edit Permission', default=lambda self: self.env.user.has_group(
        'joint_saving_scheme.group_edit_jss'), compute='_compute_has_edit_permission')

    def _compute_has_edit_permission(self):
        for rec in self:
            rec.has_edit_permission = self.env.user.has_group('joint_saving_scheme.group_edit_jss')

    def _compute_eligible_for_jss(self):
        for rec in self:
            # rec.eligible_for_jss = False
            rec.total_jss_by_aisp = 0
            rec.total_jss_by_brac = 0
            if not rec.is_aisp:
                continue
            sale_order = self.env['sale.order'].sudo()
            eligible_years = self.env['ir.config_parameter'].sudo().get_param(
                'joint_saving_scheme.eligible_years')
            eligible_sales_qty = self.env['ir.config_parameter'].sudo().get_param(
                'joint_saving_scheme.eligible_sales_quantity')
            total_years = rec._calculate_total_years()
            orders = sale_order.search([
                ('partner_id', '=', rec.id), ('state', '=', 'sale')
            ])
            total_sales = orders.order_line.filtered(lambda l: l.product_id.is_eligible_jss).mapped('product_uom_qty')
            total_sales_amount = sum(total_sales)

            if total_years >= int(eligible_years) and total_sales_amount >= int(eligible_sales_qty):
                if not rec.jss_start_date:
                    rec.jss_start_date = fields.Date.today()
                rec.eligible_for_jss = True

    def _calculate_total_years(self):
        if self.date_of_joining:
            join_date = fields.Date.from_string(self.date_of_joining)
            current_date = fields.Date.today()
            total_years = current_date.year - join_date.year - (
                    (current_date.month, current_date.day) < (join_date.month, join_date.day))
            return total_years
        return 0

    @api.depends('opening_jss_amount', 'sale_order_ids.state', 'sale_order_ids.brac_contribution_jss',
                 'sale_order_ids.aisp_contribution_jss', 'jss_interest')
    def _compute_total_jss_amount(self):
        sale_order = self.env['sale.order'].sudo()
        for record in self:
            sale_orders = sale_order.search([('partner_id', '=', record.id), ('state', '=', 'sale')])
            total_brac_contribution = sum(sale_orders.mapped('brac_contribution_jss'))
            total_aisp_contribution = sum(sale_orders.mapped('aisp_contribution_jss'))
            record.total_jss_by_aisp = total_aisp_contribution
            record.total_jss_by_brac = total_brac_contribution
            record.total_jss_amount = total_brac_contribution + total_aisp_contribution + record.opening_jss_amount
            record.grand_total_jss = total_brac_contribution + total_aisp_contribution + record.opening_jss_amount + record.jss_interest
