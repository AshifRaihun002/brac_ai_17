import datetime

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import timedelta


class JSSInheritAISP(models.Model):
    _inherit = 'res.partner'

    will_jss_effect = fields.Boolean(string='Will JSS Effect', default=False, tracking=True)
    eligible_for_jss = fields.Boolean(string='Eligible for Joint Saving Scheme', default=False, tracking=True)
    jss_start_date = fields.Date(string='JSS Start Date')

    opening_jss_amount = fields.Float(string='Opening JSS Amount', tracking=True)
    opening_aisp_calculated_jss = fields.Float(string='Opening Calculated JSS AISP', tracking=True)
    opening_brac_calculated_jss = fields.Float(string='Opening Calculated JSS BRAC', tracking=True)

    jss_interest = fields.Float(string='Opening Interest Amount', tracking=True)
    jss_interest_aisp = fields.Float(string='Opening Interest AISP', tracking=True)
    jss_interest_brac = fields.Float(string='Opening Interest BRAC', tracking=True)

    last_interest_calculated_at = fields.Datetime(string='Last Opening Balance Calculated at',
                                                  default=datetime.datetime(2024, 12, 1, 0, 0, 0), tracking=True)
    total_jss_by_aisp = fields.Float(string='Total Contribution by AISP', compute='_compute_total_jss_amount',
                                     store=True)
    cumulative_jss_by_aisp = fields.Float(string='Cumulative JSS by AISP')
    total_jss_by_brac = fields.Float(string='Total Contribution by BRAC', compute='_compute_total_jss_amount',
                                     store=True)
    cumulative_jss_by_brac = fields.Float(string='Cumulative Contribution by BRAC')

    residual_balance_aisp = fields.Float(string='Residual Balance AISP', tracking=True, default=0.0)
    residual_balance_brac = fields.Float(string='Residual Balance BRAC', tracking=True, default=0.0)

    total_jss_amount = fields.Float(string='Total JSS Amount', compute='_compute_total_jss_amount', store=True)
    total_jss_interest_amount = fields.Float(string='Total JSS Interest Amount')
    grand_total_jss = fields.Float(string='JSS Grand Total', compute='_compute_total_jss_amount', store=True)
    has_edit_permission = fields.Boolean(string='Has Edit Permission', default=lambda self: self.env.user.has_group(
        'joint_saving_scheme.group_edit_jss'), compute='_compute_has_edit_permission')

    brac_jss_calculated_line_ids = fields.One2many('brac.jss.interest.line', 'aisp_id',
                                                   string='BRAC JSS Calculated Line')

    def action_view_interest_lines(self):
        self.ensure_one()
        return {
            'name': 'JSS Interest Lines',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'brac.jss.interest.line',
            'domain': [('aisp_id', '=', self.id), ('is_calculated', '=', True),
                       ('jss_interest_id.status', '=', 'confirmed')],
        }

    def _compute_has_edit_permission(self):
        for rec in self:
            rec.has_edit_permission = self.env.user.has_group('joint_saving_scheme.group_edit_jss')

    @api.depends('opening_calculated_jss_amount')
    def _jss_interest_calculated(self):
        for rec in self:
            jss_interest_percentage = self.env['ir.config_parameter'].sudo().get_param(
                'joint_saving_scheme.jss_interest_percentage')
            if rec.opening_calculated_jss_amount:
                rec.jss_interest_calculated = rec.opening_calculated_jss_amount * int(
                    jss_interest_percentage) / 100 if jss_interest_percentage else 0
            else:
                rec.jss_interest_calculated = rec.opening_jss_amount * int(
                    jss_interest_percentage) / 100 if jss_interest_percentage else 0

    # @api.depends('jss_interest', 'jss_interest_calculated')
    # def _compute_total_jss_interest_amount(self):
    #     for rec in self:
    #         rec.total_jss_interest_amount = rec.jss_interest + rec.jss_interest_calculated

    # def calculate_opening_balance_interest(self):
    #     for rec in self:
    #         jss_interest_percentage = self.env['ir.config_parameter'].sudo().get_param(
    #             'joint_saving_scheme.jss_interest_percentage')
    #         if not jss_interest_percentage:
    #             raise UserError(_("Please set brac contributed jss interest amount before calculation"))
    #         sale_order_objs = self.env['sale.order'].sudo()
    #         orders_before_last_interest = sale_order_objs.search([('partner_id', '=', rec.id), ('state', '=', 'sale')])
    #         if not rec.opening_calculated_jss_amount:
    #             rec.opening_calculated_jss_amount = rec.opening_jss_amount+rec.cumulative_jss_by_aisp + rec.cumulative_jss_by_brac + rec.total_jss_interest_amount
    #         else:
    #
    #             rec.opening_calculated_jss_amount = rec.cumulative_jss_by_aisp + rec.cumulative_jss_by_brac + rec.total_jss_interest_amount
    #         rec.jss_interest = rec.total_jss_interest_amount
    #         rec.last_interest_calculated_at = fields.datetime.now()

    def _compute_eligible_for_jss(self):
        for rec in self:
            # rec.eligible_for_jss = False
            rec.total_jss_by_aisp = 0
            rec.total_jss_by_brac = 0
            if not rec.is_aisp or rec.aisp_status != 'active':
                rec.eligible_for_jss = False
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

            if total_years >= int(eligible_years) and total_sales_amount >= int(eligible_sales_qty) and rec.will_jss_effect:
                if not rec.jss_start_date:
                    rec.jss_start_date = fields.Date.today()
                rec.eligible_for_jss = True

    def _calculate_total_years(self):
        self.ensure_one()
        if self.date_of_joining:
            join_date = fields.Date.from_string(self.date_of_joining)
            current_date = fields.Date.today()
            total_years = current_date.year - join_date.year - (
                    (current_date.month, current_date.day) < (join_date.month, join_date.day))
            return total_years
        return 0

    @api.depends('opening_jss_amount', 'sale_order_ids.state', 'sale_order_ids.brac_contribution_jss',
                 'sale_order_ids.aisp_contribution_jss', 'jss_interest', 'last_interest_calculated_at')
    def _compute_total_jss_amount(self):
        sale_order = self.env['sale.order'].sudo()
        for record in self:
            sale_orders = sale_order.search([('partner_id', '=', record.id), ('state', '=', 'sale')])
            # cumulative_sale_orders = sale_order.search(
            #     [('partner_id', '=', record.id), ('date_order', '>=', record.last_interest_calculated_at),
            #      ('date_order', '<=', fields.datetime.now()),
            #      ('state', '=', 'sale')])
            total_brac_contribution = sum(sale_orders.mapped('brac_contribution_jss'))
            total_aisp_contribution = sum(sale_orders.mapped('aisp_contribution_jss'))
            # cumulative_brac_contribution = sum(cumulative_sale_orders.mapped('brac_contribution_jss'))
            # cumulative_aisp_contribution = sum(cumulative_sale_orders.mapped('aisp_contribution_jss'))
            # record.cumulative_jss_by_aisp = cumulative_aisp_contribution
            # record.cumulative_jss_by_brac = cumulative_brac_contribution
            record.total_jss_by_aisp = total_aisp_contribution
            record.total_jss_by_brac = total_brac_contribution
            if not record.last_interest_calculated_at or record.last_interest_calculated_at <= datetime.datetime(2024,
                                                                                                                 12, 1,
                                                                                                                 0, 0,
                                                                                                                 0):
                total_jss_amount = total_brac_contribution + total_aisp_contribution + record.opening_jss_amount + record.jss_interest
                record.cumulative_jss_by_aisp = total_aisp_contribution
                record.cumulative_jss_by_brac = total_brac_contribution
            else:
                total_jss_amount = record.opening_jss_amount + record.jss_interest + record.total_jss_by_aisp+record.total_jss_by_brac
            record.total_jss_amount = total_jss_amount
            if not record.last_interest_calculated_at or record.last_interest_calculated_at <= datetime.datetime(2024,
                                                                                                                 12, 1,
                                                                                                                 0, 0,
                                                                                                                 0):
                record.grand_total_jss = total_jss_amount
            else:
                record.grand_total_jss = total_jss_amount + record.jss_interest_aisp + record.jss_interest_brac
