from odoo import models, fields, api, _
from datetime import datetime


class AISP(models.Model):
    _inherit = 'res.partner'

    aisp_sales_target_line_ids = fields.One2many('brac.aisp.sales.target.line', 'aisp_id',
                                                 string="AISP Sales Target Lines")
    total_target_value = fields.Float(string="Total Target Value", compute='_compute_total_target_value', store=True)
    total_target_achieved = fields.Float(string="Total Target Achieved", compute='_compute_total_target_achieved',
                                         store=True)
    overall_completion_percentage = fields.Float(string="Overall Completion Percentage",
                                                 compute='_compute_overall_completion_percentage', store=True)

    sale_order_ids = fields.One2many('sale.order', 'partner_id', string="Sales Orders")
    sales_target_id = fields.Many2one('brac.sales.target', string='Sales Target', required=True)

    def _calculate_total_years(self):
        if self.date_of_joining:
            join_date = fields.Date.from_string(self.date_of_joining)
            current_date = fields.Date.today()
            total_years = current_date.year - join_date.year - (
                    (current_date.month, current_date.day) < (join_date.month, join_date.day))
            return total_years
        return 0

    @api.depends('aisp_sales_target_line_ids')
    def _compute_eligible_for_jss(self):
        jss_config = self.env['res.config.settings'].search([], limit=1)
        for record in self:
            total_years = record._calculate_total_years()  # Implement this method to calculate years
            total_sales_quantity = sum(record.aisp_sales_target_line_ids.mapped('target_achieved')) / 12
            if total_years >= jss_config.eligible_years and total_sales_quantity >= jss_config.eligible_sales_quantity:
                if not record.eligible_for_jss:
                    record.jss_start_date = datetime.now()
                record.eligible_for_jss = True
            else:
                record.eligible_for_jss = False

    @api.depends('sale_order_ids')
    def _compute_total_jss_amount(self):
        for record in self:
            total_jss = sum(
                order.brac_contribution_jss + order.aisp_contribution_jss for order in record.sale_order_ids if
                order.state == 'done')
            record.total_jss_amount = total_jss

    @api.depends('aisp_sales_target_line_ids')
    def _compute_total_target_value(self):
        for record in self:
            record.total_target_value = sum(record.aisp_sales_target_line_ids.mapped('target_value'))

    @api.depends('aisp_sales_target_line_ids')
    def _compute_total_target_achieved(self):
        for record in self:
            record.total_target_achieved = sum(record.aisp_sales_target_line_ids.mapped('target_achieved'))

    @api.depends('total_target_value', 'total_target_achieved')
    def _compute_overall_completion_percentage(self):
        for record in self:
            if record.total_target_value:
                record.overall_completion_percentage = (record.total_target_achieved / record.total_target_value) * 100
            else:
                record.overall_completion_percentage = 0.0


class AISPSalesTargetLine(models.Model):
    _name = 'brac.aisp.sales.target.line'
    _description = 'AISP Sales Target Line'

    name = fields.Char(string="Description", required=True)
    sales_target_id = fields.Many2one('brac.sales.target', string='Sales Target Line', required=True)
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', related='sales_target_id.asc_id',
                             required=True)
    aisp_id = fields.Many2one('res.partner', string='AISP', domain=[('asc_id', '=', asc_id)], required=True,
                              ondelete='cascade')
    # product_id = fields.Many2one('product.product', related='sales_target_line_id.product_id', string="Product",
    #                              store=True, readonly=True)
    target_value = fields.Float(string="Assigned Target")
    target_achieved = fields.Float(string="Target Achieved", default=0.0)
    # completion_percentage = fields.Float(string="Completion Percentage", compute='_compute_completion_percentage',
    #                                      store=True)

    completion_percentage = fields.Float(string="Completion Percentage", compute='_compute_completion_percentage',
                                         store=True)

    @api.depends('target_value', 'target_achieved')
    def _compute_completion_percentage(self):
        SaleOrder = self.env['sale.order']
        for record in self:
            total_sales = SaleOrder.search([
                ('partner_id', '=', record.aisp_id.id),
                ('date_order', '>=', record.sales_target_id.date_from),
                ('date_order', '<=', record.sales_target_id.date_to),
                ('state', '=', 'sale')  # or 'done' if that's the final state
            ]).mapped('order_line.product_qty')
            total_sales_amount = sum(total_sales)
            # willbe removed afer saleorder properly integrated
            record.target_achieved = total_sales_amount
            record.completion_percentage = (
                                                       total_sales_amount / record.target_value) * 100 if record.target_value else 0
            # record.completion_percentage = (total_sales_amount / record.target_achieved) * 100 if record.target_achieved else 0

    # @api.depends('target_value', 'target_achieved')
    # def _compute_completion_percentage(self):
    #     for record in self:
    #         if record.target_value:
    #             record.completion_percentage = (record.target_achieved / record.target_value) * 100
    #         else:
    #             record.completion_percentage = 0.0

    @api.model
    def create(self, vals):
        if 'name' not in vals or not vals['name']:
            target_line = self.env['brac.aisp.sales.target.line'].browse(vals.get('sales_target_id'))
            aisp = self.env['res.partner'].browse(vals.get('aisp_id'))
            vals['name'] = f"{aisp.name} - {target_line.product_id.name}"
        return super(AISPSalesTargetLine, self).create(vals)
