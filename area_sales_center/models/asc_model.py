# -*- coding: utf-8 -*-

from odoo import models, fields, api


class SaleDay(models.Model):
    _name = 'misl.sale.day'
    _description = 'Sales Day'

    name = fields.Selection([
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday')
    ], string='Day of the Week', required=True)
    tag = fields.Char(string='Tag')


class ASCRoadmapConf(models.Model):
    _inherit = 'misl.roadmap'
    _description = 'Roadmap configuration for brac Ai'

    asc_ids = fields.One2many('misl.area.sales.center', 'roadmap_id', string='Area Sales Centers')
    asm_ids = fields.One2many('hr.employee', 'roadmap_id', string='ASMs', compute='_compute_asm_ids', store=True)

    @api.depends('asc_ids')
    def _compute_rsm_ids(self):
        for record in self:
            record.asm_ids = record.asc_ids.mapped('asm_id')


# class InheritRoadmapConf(models.Model):
#     _inherit = 'misl.roadmap'
#
#     asc_ids = fields.One2many('misl.area.sales.center', 'roadmap_id', string='Area Sales Centers', store=True)

class AreaSalesCenter(models.Model):
    _name = 'misl.area.sales.center'
    _description = 'brac area_sales_center'

    code = fields.Char(string='Code', required=True, copy=False, readonly=True, index=True, default='New')
    name = fields.Char(string='Name', required=True)
    # Relationships
    asm_id = fields.Many2one('hr.employee', string='ASM', required=True)
    zsm_id = fields.Many2one('hr.employee', related='region_id.zone_id.zsm_id', string='ZSM', readonly=True,
                             store=True)
    rsm_id = fields.Many2one('hr.employee', related='region_id.rsm_id', string='RSM', readonly=True,
                             store=True)
    zone_id = fields.Many2one('misl.zone', related='region_id.zone_id', string='Zone', readonly=True,
                              store=True)
    region_id = fields.Many2one('misl.region', string='Region', required=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', required=True)
    district_id = fields.Many2one('misl.district', string='District')
    division_id = fields.Many2one('misl.division', related='district_id.division_id', string='Division', readonly=True,
                                  store=True)
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse')
    sales_day = fields.Selection([('saturday', 'Saturday'),
                                  ('sunday', 'Sunday'),
                                  ('monday', 'Monday'),
                                  ('tuesday', 'Tuesday'),
                                  ('wednesday', 'Wednesday'),
                                  ('thursday', 'Thursday'),
                                  ('friday', 'Friday'), ], string="Sales Day", required=True)
    # sales_days_ids = fields.Many2many('misl.sale.day', string='Sales Days')
    # Computed fields
    number_of_ln2 = fields.Integer(string='Number of LN2', compute='_compute_ln2', readonly=True)
    # number_of_ln2 = fields.Integer(string='Number of LN2')
    # number_of_semen_container = fields.Integer(string='Number of Semen Containers')
    number_of_semen_container = fields.Integer(string='Number of Semen Containers', compute='_compute_semen_container',
                                               readonly=True)

    # Other fields
    number_of_union = fields.Integer(string='Number of Unions')
    number_of_union_covered = fields.Integer(string='Number of Unions Covered')

    number_of_AISP = fields.Integer(string='Total Number of AISP')
    number_of_cattle = fields.Integer(string='Number of Cattle')
    number_of_goat = fields.Integer(string='Number of Goats')
    number_of_buffalo = fields.Integer(string='Number of Buffalo')
    number_of_breedable_cow = fields.Integer(string='Number of Breedable Cows')


    def _calculated_aisp_union_covered(self):
        if self.id:
            aisp_number = self.env['res.partner'].sudo().search([('asc_id', '=', int(self.id))])
            self.number_of_AISP = sum(aisp_number)

    @api.model
    def create(self, vals):
        if vals.get('code', 'New') == 'New':
            vals['code'] = self.env['ir.sequence'].next_by_code('area.sales.center.sequence') or 'New'
        asc = super(AreaSalesCenter, self).create(vals)
        warehouse = self.env['stock.warehouse'].sudo().create({
            'name': asc.name,
            'code': 'W-' + asc.code[-3:],
            'partner_id': self.env['res.partner'].create({'name': asc.name}).id,
            # Create a related partner for the warehouse
        })
        asc.warehouse_id = warehouse.id

        return asc

    @api.depends('warehouse_id')
    def _compute_semen_container(self):
        for record in self:
            semen_container_product = self.env['product.product'].search([('name', '=', 'Semen Container')],
                                                                         limit=1)  # Adjust the search criteria based on your setup
            if semen_container_product:
                quants = self.env['stock.quant'].search([
                    ('product_id', '=', semen_container_product.id),
                    ('location_id', 'child_of', record.warehouse_id.view_location_id.id)
                ])
                record.number_of_semen_container = sum(quants.mapped('quantity'))
            else:
                record.number_of_semen_container = 0

    #
    @api.depends('warehouse_id')
    def _compute_ln2(self):
        for record in self:
            ln2_product = self.env['product.product'].search([('name', '=', 'LN2')],
                                                             limit=1)  # Adjust the search criteria based on your setup
            if ln2_product:
                quants = self.env['stock.quant'].search([
                    ('product_id', '=', ln2_product.id),
                    ('location_id', 'child_of', record.warehouse_id.view_location_id.id)
                ])
                record.number_of_ln2 = sum(quants.mapped('quantity'))
            else:
                record.number_of_ln2 = 0

    @api.depends('asm_id')
    def _compute_available_sales_days(self):
        for record in self:
            if record.asm_id:
                taken_days = self.env['misl.area.sales.center'].search([
                    ('asm_id', '=', record.asm_id.id),
                    ('id', '!=', record.id)
                ]).mapped('sales_days_ids')
                taken_days_ids = [day.id for day in taken_days]
                record.available_sales_days_ids = self.env['misl.sale.day'].search([('id', 'not in', taken_days_ids)])
            else:
                record.available_sales_days_ids = self.env['misl.sale.day'].search([])
