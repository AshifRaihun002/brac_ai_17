# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ASCRoadmapConf(models.Model):
    _inherit = 'misl.roadmap'
    _description = 'Roadmap configuration for brac Ai'

    asc_ids = fields.One2many('misl.area.sales.center', 'roadmap_id', string='Area Sales Centers')
    asc_count = fields.Integer('ASC Count', compute='_compute_asc_count')

    @api.depends('asc_ids')
    def _compute_asc_count(self):
        for rec in self:
            rec.asc_count = len(rec.asc_ids.ids)

    # asm_ids = fields.One2many('hr.employee', 'roadmap_id', string='ASMs', compute='_compute_asm_ids', store=True)

    # @api.depends('asc_ids')
    # def _compute_asm_ids(self):
    #     for record in self:
    #         record.asm_ids = record.asc_ids.mapped('asm_id')


# class InheritRoadmapConf(models.Model):
#     _inherit = 'misl.roadmap'
#
#     asc_ids = fields.One2many('misl.area.sales.center', 'roadmap_id', string='Area Sales Centers', store=True)
class UnionInherit(models.Model):
    _inherit = 'misl.union'
    _description = 'Union configuration in roadmap_conf'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)',
                             domain='[("district_id", "=", district_id)]')


class ThanaInherit(models.Model):
    _inherit = 'misl.thana'
    _description = 'Thana or Upazila configuration in roadmap_conf'

    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Center(ASC)',
                               domain='[("district_id", "=", district_id)]',compute='_compute_ascs')

    def _compute_ascs(self):
        for record in self:
            unions = self.env['misl.union'].search([('thana_id', '=', record.id)])
            record.asc_ids = unions.mapped('asc_id')


class AreaSalesCenter(models.Model):
    _name = 'misl.area.sales.center'
    _description = 'brac area_sales_center'

    code = fields.Char(string='Code', required=True)
    name = fields.Char(string='Name', required=True)
    # Relationships
    asm_id = fields.Many2one('hr.employee', string='ASM', required=True)
    asm_ident = fields.Char(string='ASM Identification', related='asm_id.employee_identification', store=True)
    district_id = fields.Many2one('misl.district', string='District', required=True)
    region_id = fields.Many2one('misl.region', related='district_id.region_id', string='Region', required=True)
    zsm_id = fields.Many2one('hr.employee', related='region_id.zone_id.zsm_id', string='ZSM', readonly=True,
                             store=True)
    rsm_id = fields.Many2one('hr.employee', related='region_id.rsm_id', string='RSM', readonly=True,
                             store=True)
    zone_id = fields.Many2one('misl.zone', related='region_id.zone_id', string='Zone', readonly=True,
                              store=True)

    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', related='region_id.roadmap_id', store=True)

    # division_id = fields.Many2one('misl.division', related='district_id.division_id', string='Division', readonly=True,
    #                               store=True)
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse', readonly=True)
    sales_day = fields.Selection([
        ('mon', 'Monday'),
        ('tue', 'Tuesday'),
        ('wed', 'Wednesday'),
        ('thu', 'Thursday'),
        ('fri', 'Friday'),
        ('sat', 'Saturday'),
        ('sun', 'Sunday')
    ], string="Sales Day", required=True)
    # sales_days_ids = fields.Many2many('misl.sale.day', string='Sales Days')
    # Computed fields
    number_of_ln2 = fields.Integer(string='Number of LN2 container', compute='_compute_ln2', readonly=True)
    number_of_ln2_capacity = fields.Integer(string='LN2 Capacity (Liter)', compute='_compute_ln2', readonly=True)
    # number_of_ln2 = fields.Integer(string='Number of LN2')
    # number_of_semen_container = fields.Integer(string='Number of Semen Containers')
    number_of_semen_container = fields.Integer(string='Number of Semen Containers', compute='_compute_semen_container',
                                               readonly=True)
    number_of_semen_capacity = fields.Integer(string='Semen Container Capacity (doses)', compute='_compute_ln2',
                                              readonly=True)

    union_ids = fields.One2many('misl.union', 'asc_id', string='Unions')
    # Other fields
    number_of_union = fields.Integer(string='Number of Unions', compute='_compute_union_numbers')

    thana_ids = fields.Many2many('misl.thana', string='Upazilas', compute='_compute_thana_ids', store=True)
    number_of_thana = fields.Integer(string='Number of Upazilas', compute='_compute_thana_ids')

    @api.depends('union_ids')
    def _compute_thana_ids(self):
        for record in self:
            record.thana_ids = record.union_ids.mapped('thana_id')
            record.number_of_thana = len(record.thana_ids)

    @api.depends('union_ids')
    def _compute_union_numbers(self):
        for record in self:
            record.number_of_union = len(record.union_ids)

    number_of_cattle = fields.Integer(string='Number of Cattle')
    number_of_goat = fields.Integer(string='Number of Goats')
    number_of_buffalo = fields.Integer(string='Number of Buffalo')
    number_of_breedable_cow = fields.Integer(string='Number of Breedable Cows')
    creation_date = fields.Date(string='Creation Date', default=fields.Date.today())

    @api.model
    def create(self, vals):
        if vals.get('code', 'New') == 'New':
            vals['code'] = self.env['ir.sequence'].next_by_code('area.sales.center.sequence') or 'New'
        asc = super(AreaSalesCenter, self).create(vals)
        warehouse = self.env['stock.warehouse'].sudo().create({
            'name': asc.name,
            'code': asc.name[0:30],
            'partner_id': self.env['res.partner'].create({'name': asc.name}).id,
            # Create a related partner for the warehouse
        })
        asc.warehouse_id = warehouse.id

        return asc

    @api.depends('warehouse_id')
    def _compute_semen_container(self):
        for record in self:
            semen_container_product = self.env['product.product'].search([('is_semen_container', '=', True)], limit=1)
            # Adjust the search criteria based on your setup
            if semen_container_product:
                quants = self.env['stock.quant'].search([
                    ('product_id', '=', semen_container_product.id),
                    ('location_id', '=', record.warehouse_id.lot_stock_id.id)
                ])
                record.number_of_semen_container = sum(quants.mapped('quantity'))
            else:
                record.number_of_semen_container = 0

    def name_get(self):
        # result = super(AISP, self).name_get()
        result = []
        for rec in self:
            if len(super(AreaSalesCenter, rec).name_get()) != 0:
                name = super(AreaSalesCenter, rec).name_get()[0][1]
                name = f"{name} ({rec.code})"
            result.append((rec.id, name))
        return result
        # return [(rec.id, f"{rec.sequence}. {rec.name}") for rec in result]

    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        args = args or []
        domain = args + ['|', ('name', operator, name), ('code', operator, name)]
        partners = self.search(domain, limit=limit)
        return partners.name_get()

    @api.depends('warehouse_id')
    def _compute_ln2(self):
        for record in self:
            ln2_product = self.env['product.product'].search([('is_ln2_product', '=', True)], limit=1)
            # Adjust the search criteria based on your setup
            if ln2_product:
                quants = self.env['stock.quant'].search([
                    ('product_id', '=', ln2_product.id),
                    ('location_id', '=', record.warehouse_id.lot_stock_id.id)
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
