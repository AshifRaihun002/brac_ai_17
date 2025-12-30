# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.osv import expression
from odoo.exceptions import UserError


# class ASCHrEmployee(models.Model):
#     _name = 'hr.employee'
#     _inherit = ['hr.employee', 'model.signature']
#     is_sales_team = fields.Boolean(string='Sales Team', default=False)
#     zone_id = fields.Many2one('misl.zone', string='Zone')
#     region_id = fields.Many2one('misl.region', domain="""[("zone_id", "=", zone_id)]""", string='Region')


class ASCRoadmapConf(models.Model):
    _inherit = 'misl.roadmap'
    _description = 'Roadmap configuration for brac Ai'

    asc_ids = fields.Many2many('misl.area.sales.center', compute='_compute_asc', string='Area Sales Centers',
                               store=False)
    asc_count = fields.Integer('ASC Count', compute='_compute_asc')

    def _compute_asc(self):
        asc_sudo = self.env['misl.area.sales.center'].sudo()
        for rec in self:
            ascs = asc_sudo.search([('roadmap_id', '=', rec.id)])
            rec.asc_ids = ascs.ids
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
    _description = 'Union configuration'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)',
                             domain='[("region_id", "=", region_id)]', readonly=True, tracking=True)


class ThanaInherit(models.Model):
    _inherit = 'misl.thana'
    _description = 'Thana or Upazila configuration in roadmap_conf'

    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Center(ASC)',
                               domain='[("region_id", "=", region_id)]', compute='_compute_ascs', tracking=True)

    def _compute_ascs(self):
        for record in self:
            query = f"""SELECT misl_area_sales_center_id
                               FROM misl_area_sales_center_misl_thana_rel
                               WHERE misl_thana_id = {record.ids[0]}
                            """
            self.env.cr.execute(query)
            fet = self.env.cr.fetchall()
            rec = [x[0] for x in fet]
            record.asc_ids = [(6, 0, rec)]


class AreaSalesCenter(models.Model):
    _name = 'misl.area.sales.center'
    _description = 'brac area_sales_center'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']

    code = fields.Char(string='ASC Code', required=True, tracking=True)
    name = fields.Char(string='ASC Name', required=True, tracking=True)
    # Relationships
    asm_id = fields.Many2one('hr.employee', string='ASM',
                             required=True, tracking=True)
    asm_ident = fields.Char(string='ASM Identification', related='asm_id.employee_identification', store=True)
    zone_id = fields.Many2one('misl.zone', string='Zone', required=True, tracking=True)
    zsm_id = fields.Many2one('hr.employee', related='region_id.zone_id.zsm_id', string='ZSM', readonly=True,
                             store=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', store=True, tracking=True)
    region_id = fields.Many2one('misl.region', string='Region', required=True, tracking=True)
    rsm_id = fields.Many2one('hr.employee', related='region_id.rsm_id', string='RSM', readonly=True,
                             store=True)

    district_ids = fields.Many2many('misl.district', string='District', tracking=True)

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
    ], string="Sales Day", required=True, tracking=True)
    # sales_days_ids = fields.Many2many('misl.sale.day', string='Sales Days')
    # Computed fields
    number_of_ln2 = fields.Integer(string='Number of LN2 container', tracking=True)
    ln2_capacity = fields.Integer(string='LN2 Capacity (Liter)', default=0, tracking=True)
    # number_of_ln2 = fields.Integer(string='Number of LN2')
    # number_of_semen_container = fields.Integer(string='Number of Semen Containers')
    number_of_semen_container = fields.Integer(string='Number of Semen Containers', compute='_compute_semen_container')
    number_of_semen_capacity = fields.Integer(string='Number of Semen Container Capacity (Dozes)')
    number_of_semen_dozes = fields.Integer(string='Number of Semen Dozes', compute='_compute_semen_dozes')
    semen_capacity_percentage = fields.Float(string='Semen Capacity Percentage %', compute='_compute_semen_dozes',
                                             default=0.0)

    union_ids = fields.One2many('misl.union', 'asc_id', string='Union Names')
    # Other fields
    number_of_union = fields.Integer(string='Number of Total Unions', compute='_compute_union_numbers')

    thana_ids = fields.Many2many('misl.thana', string='Upazila Names', tracking=True)
    number_of_thana = fields.Integer(string='Number of Upazilas', compute='_compute_thana_ids')

    # roadmap_domain = fields.Binary(string='Roadmap Domain', compute='_compute_roadmap_domain')
    region_domain = fields.Binary(string='Region Domain', compute='_compute_region_domain')

    can_edit_all = fields.Boolean(string='Can Edit All', default=lambda self: self.env.user.user_has_groups(
        'area_sales_center.group_asc_view_edit'), compute='_compute_can_edit', copy=False)

    # district_domain = fields.Binary(string='District Domain', compute='_compute_district_domain')
    # upazila_domain = fields.Binary(string='Upazila Domain', compute='_compute_upazila_domain')
    # union_domain = fields.Binary(string='Union Domain', compute='_compute_union_domain')

    def _compute_semen_dozes(self):
        semen_products = self.env['product.product'].sudo().search([('is_eligible_jss', '=', True)])
        for record in self:
            if semen_products:
                quants = self.env['stock.quant'].search([
                    ('product_id', 'in', semen_products.ids),
                    ('location_id', '=', record.warehouse_id.lot_stock_id.id)
                ])
                record.number_of_semen_dozes = sum(quants.mapped('quantity'))
                record.semen_capacity_percentage = (
                                                               record.number_of_semen_dozes / record.number_of_semen_capacity) * 100 if record.number_of_semen_capacity else 0.0
            else:
                record.number_of_semen_dozes = 0
                record.semen_capacity_percentage = 0.0

    # @api.onchange('roadmap_id')
    # def _onchange_roadmap_id(self):
    #     for rec in self:
    #         if rec.roadmap_id:
    #             if not rec.zone_id:
    #                 rec.zone_id = rec.roadmap_id.zone_id

    # def button_validate_union_thana(self):
    #     for rec in self:
    #         self_thanas = rec.thana_ids.ids
    #         unions = rec.union_ids
    #         other_thana_ids = list(set(unions.thana_id.ids) - set(self_thanas))
    #         other_thanas = self.env['misl.thana'].sudo().search([('id', 'in', other_thana_ids)])
    #
    #         # if other_thanas:
    #         #     warning = {'warning': {
    #         #         'title': 'Multiple Thana Warning',
    #         #         'message': f"Union has been assigned to Thana {other_thanas}",
    #         #         'type': 'warning'
    #         #     }}
    #         #     return warning
    #         aisps_in_unions = self.env['res.partner'].sudo().search([('union_id.asc_id', '=', self.id)])
    #         aisp_asc_ids = aisps_in_unions.asc_id.ids
    #         other_asc_ids = list(set(aisp_asc_ids) - set([rec.id]))
    #         other_ascs = self.env['misl.area.sales.center'].sudo().search([('id', 'in', other_asc_ids)])
    #
    #         if other_asc_ids or other_thanas:
    #             raise UserError(
    #                 f"Union has missing assignment of Thana {[thana.name for thana in other_thanas]} and assigned to ASC {[asc.name for asc in other_ascs]}")

    def _compute_can_edit(self):
        for rec in self:
            if rec.env.user.user_has_groups('area_sales_center.group_asc_view_edit'):
                rec.can_edit_all = True
            else:
                rec.can_edit_all = False

    @api.onchange('region_id')
    def _onchange_region_id(self):
        for rec in self:
            if rec.region_id:
                if not rec.zone_id:
                    rec.zone_id = rec.region_id.zone_id
                if not rec.roadmap_id:
                    rec.roadmap_id = rec.region_id.roadmap_id
                if rec.district_ids:
                    rec.district_ids = False

    @api.onchange('zone_id')
    def _onchange_zone_id(self):
        for rec in self:
            if rec.zone_id:
                if rec.roadmap_id:
                    rec.roadmap_id = False
                if rec.region_id:
                    rec.region_id = False

    # @api.onchange('district_ids')
    # def _onchange_zone_id(self):
    #     for rec in self:
    #         if rec.thana_ids:
    #             rec.thana_ids = False
    #         if rec.union_ids:
    #             rec.union_ids = False

    # @api.onchange('thana_ids')
    # def _onchange_thana_ids(self):
    #     for rec in self:
    #         if rec.union_ids:
    #             rec.union_ids = False

    # @api.depends('zone_id')
    # def _compute_roadmap_domain(self):
    #     for rec in self:
    #         if not rec.zone_id:
    #             rec.roadmap_domain = []
    #         else:
    #             rec.roadmap_domain = [('zone_id', '=', rec.zone_id.id)]

    @api.depends('zone_id')
    def _compute_region_domain(self):
        for rec in self:
            rec.region_domain = []
            if rec.zone_id:
                rec.region_domain.append(('zone_id', '=', rec.zone_id.id))

    # @api.depends('region_id')
    # def _compute_district_domain(self):
    #     for rec in self:
    #         rec.district_domain = []
    #         # if rec.zone_id:
    #         #     rec.district_domain.append(('zone_id', '=', rec.zone_id.id))
    #         # if rec.roadmap_id:
    #         #     rec.district_domain.append(('roadmap_id', '=', rec.roadmap_id.id))
    #         if not rec.region_id:
    #             rec.district_domain = [('1', '!=', '1')]
    #         if rec.region_id:
    #             rec.district_domain.append(('region_id', '=', rec.region_id.id))

    # @api.depends('district_ids')
    # def _compute_upazila_domain(self):
    #     for rec in self:
    #         rec.upazila_domain = []
    #         # if rec.zone_id:
    #         #     rec.upazila_domain.append(('zone_id', '=', rec.zone_id.id))
    #         # if rec.roadmap_id:
    #         #     rec.upazila_domain.append(('roadmap_id', '=', rec.roadmap_id.id))
    #         # if rec.region_id:
    #         #     rec.upazila_domain.append(('region_id', '=', rec.region_id.id))
    #         if rec.district_ids:
    #             rec.upazila_domain.append(('district_id', 'in', rec.district_ids.id))

    # @api.depends('district_ids', 'thana_ids')
    # def _compute_union_domain(self):
    #     for rec in self:
    #         rec.union_domain = []
    #         # if rec.zone_id:
    #         #     rec.union_domain.append(('zone_id', '=', rec.zone_id.id))
    #         # if rec.roadmap_id:
    #         #     rec.union_domain.append(('roadmap_id', '=', rec.roadmap_id.id))
    #         # if rec.region_id:
    #         #     rec.union_domain.append(('region_id', '=', rec.region_id.id))
    #         if rec.district_ids:
    #             rec.union_domain.append(('district_id', 'in', rec.district_ids.id))
    #         if rec.thana_ids:
    #             rec.union_domain.append(('thana_id', 'in', rec.thana_ids.id))

    @api.depends('thana_ids')
    def _compute_thana_ids(self):
        for record in self:
            # record.thana_ids = record.union_ids.mapped('thana_id')
            record.number_of_thana = len(record.thana_ids)
            for thana_id in record.thana_ids:
                if record.id not in thana_id.asc_ids.ids:
                    thana_id.asc_ids = thana_id.asc_ids + record

    @api.depends('union_ids')
    def _compute_union_numbers(self):
        for record in self:
            record.number_of_union = len(record.union_ids)
            # for union_id in record.union_ids:
            #     union_id.asc_id = record.id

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

    def action_open_stock_quant(self):
        self.ensure_one()
        return {
            'name': 'Current Stock',
            'type': 'ir.actions.act_window',
            'res_model': 'stock.quant',
            'view_mode': 'tree',
            'view_id': self.env.ref('stock.view_stock_quant_tree').id,
            'domain': [('location_id', 'child_of', self.warehouse_id.lot_stock_id.id)],
            'context': {'search_default_productgroup': 1, 'create': False, 'edit': False, 'delete': False},
        }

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

    # deprecated
    # def name_get(self):
    #     # result = super(AISP, self).name_get()
    #     result = []
    #     for rec in self:
    #         if len(super(AreaSalesCenter, rec).name_get()) != 0:
    #             name = super(AreaSalesCenter, rec).name_get()[0][1]
    #             name = f"{name} ({rec.code})"
    #         result.append((rec.id, name))
    #     return result
    # return [(rec.id, f"{rec.sequence}. {rec.name}") for rec in result]

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.name} ({rec.code})" if rec.code else f"{rec.name}"

    # @api.model
    # def name_search(self, name='', args=None, operator='ilike', limit=100):
    #     args = args or []
    #     domain = args + ['|', ('name', operator, name), ('code', operator, name)]
    #     partners = self.search(domain, limit=limit)
    #     return partners.name_get()

    @api.model
    def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None):
        domain = domain or []
        if operator != 'ilike' or (name or '').strip():
            name_domain = ['|', ('name', 'ilike', name), ('code', operator, name)]
            domain = expression.AND([name_domain, domain])
        return self._search(domain, limit=limit, order=order)

    # @api.depends('warehouse_id')
    # def _compute_ln2(self):
    #     for record in self:
    #         ln2_product = self.env['product.product'].search([('is_ln2_product', '=', True)], limit=1)
    #         # Adjust the search criteria based on your setup
    #         if ln2_product:
    #             quants = self.env['stock.quant'].search([
    #                 ('product_id', '=', ln2_product.id),
    #                 ('location_id', '=', record.warehouse_id.lot_stock_id.id)
    #             ])
    #             record.number_of_ln2 = sum(quants.mapped('quantity'))
    #         else:
    #             record.number_of_ln2 = 0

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
