# -*- coding: utf-8 -*-


from odoo import models, fields, api


class SalesTargetLine(models.Model):
    _name = 'brac.sales.target.line'
    _description = 'Sales Target Line'

    name = fields.Char(string="Description")
    product_id = fields.Many2one('product.product', string="Product", required=True)
    target_jan = fields.Float(string="January")
    target_feb = fields.Float(string="February")
    target_mar = fields.Float(string="March")
    target_apr = fields.Float(string="April")
    target_may = fields.Float(string="May")
    target_jun = fields.Float(string="June")
    target_jul = fields.Float(string="July")
    target_aug = fields.Float(string="August")
    target_sep = fields.Float(string="September")
    target_oct = fields.Float(string="October")
    target_nov = fields.Float(string="November")
    target_dec = fields.Float(string="December")
    target_id = fields.Many2one('brac.sales.target', string="Sales Target", ondelete='cascade')

    @api.depends('target_jan', 'target_feb', 'target_mar', 'target_apr', 'target_may', 'target_jun', 'target_jul',
                 'target_aug', 'target_sep', 'target_oct', 'target_nov', 'target_dec')
    def _compute_yearly_target(self):
        for line in self:
            line.yearly_target = sum([
                line.target_jan, line.target_feb, line.target_mar, line.target_apr, line.target_may,
                line.target_jun, line.target_jul, line.target_aug, line.target_sep, line.target_oct,
                line.target_nov, line.target_dec
            ])

    yearly_target = fields.Float(string="Yearly Target", compute="_compute_yearly_target", store=True)


class SalesTarget(models.Model):
    _name = 'brac.sales.target'
    _description = 'Sales Target'

    name = fields.Char(string="Name", required=True, copy=False, readonly=True, index=True, default='New')

    asc_id = fields.Many2one('misl.area.sales.center', string="ASC", required=True)
    # zone_id = fields.Many2one('misl.zone', string="Zone", compute='_compute_zone_region', store=True)
    zone_id = fields.Many2one('misl.zone', string="Zone", related='asc_id.zone_id', store=True)
    asm_id = fields.Many2one('hr.employee', related='asc_id.asm_id', string='ASM', required=True,
                             store=True)
    region_id = fields.Many2one('misl.region', string="Region", related='asc_id.region_id', store=True)
    # fiscal_year = fields.Char(string="Fiscal Year")
    fiscal_year = fields.Many2one('account.fiscal.year', string='Fiscal Year', required=True)
    date_from = fields.Date(string="From Date", related='fiscal_year.date_from', required=True)
    date_to = fields.Date(string="To Date", related='fiscal_year.date_to', required=True)
    yearly_sales_target_quantity = fields.Float(string="Yearly Sales Target Quantity",
                                                compute='_compute_yearly_sales_target_quantity', store=True)
    weekly_target_quantity = fields.Float(string="Weekly Target Quantity", compute='_compute_weekly_target_quantity',
                                          store=True)
    # target_achieved_percentage = fields.Float(string="Target Achieved Percentage", compute='_compute_target_achieved_percentage', store=True)
    target_achieved_percentage = fields.Float(string="Target Achieved Percentage",
                                              compute='_compute_target_achieved_percentage', store=True)
    # target_achieved_percentage = fields.Float(string="Target Achieved Percentage", store=True)
    aisp_sales_target_line_ids = fields.One2many('brac.aisp.sales.target.line', 'sales_target_id',
                                                 string="AISP Sales Target Lines")
    target_line_ids = fields.One2many('brac.sales.target.line', 'target_id', string="Sales Target Lines")

    # @api.depends('asc_id')
    # def _compute_zone_region(self):
    #     for record in self:
    #         record.zone_id = record.asc_id.zone_id
    #         record.region_id = record.asc_id.region_id
    #
    # @api.depends('asc_id')
    # def _compute_asm(self):
    #     for record in self:
    #         record.asm_id = record.asc_id.asm_id

    @api.depends('target_line_ids.yearly_target')
    def _compute_yearly_sales_target_quantity(self):
        for record in self:
            record.yearly_sales_target_quantity = sum(record.target_line_ids.mapped('yearly_target'))

    @api.depends('yearly_sales_target_quantity')
    def _compute_weekly_target_quantity(self):
        for record in self:
            record.weekly_target_quantity = int(record.yearly_sales_target_quantity / 52)

    @api.depends('yearly_sales_target_quantity')
    def _compute_target_achieved_percentage(self):
        SaleOrder = self.env['sale.order'].sudo()
        for record in self:
            total_sales = SaleOrder.search([
                ('asc_id', '=', record.asc_id.id),
                ('date_order', '>=', record.date_from),
                ('date_order', '<=', record.date_to),
                ('state', '=', 'sale')
            ]).mapped('order_line.product_qty')
            total_sales_amount = sum(total_sales)
            record.target_achieved_percentage = (
                                                        total_sales_amount / record.yearly_sales_target_quantity) * 100 if record.yearly_sales_target_quantity else 0

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('sales.target.sequence') or 'New'
        return super(SalesTarget, self).create(vals)
