# -*- coding: utf-8 -*-

from odoo import models, fields, api


class InheritAnimalProfile(models.Model):
    _inherit = 'animal.profile'
    # _sql_constraints = [
    #     ('unique_animal_roadmap', 'unique(roadmap_id, id)',
    #      'An animal profile can only be assigned to one roadmap at a time!')
    # ]
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap')
    roadmap_start_date = fields.Date(string='Roadmap Start Date')
    roadmap_end_date = fields.Date(string='Roadmap End Date', tracking=True)
    roadmap_history_ids = fields.One2many('animal.roadmap.history', 'animal_id', string='Roadmap Histories')
    onhand_qty = fields.Float(string='Onhand Quantity', related='production_lot_id.product_qty')

    # current_stock = fields.Float(string='Current Stock', compute='_compute_current_stock', store=True)
    # @api.depends('animal_id')
    # def _compute_current_stock(self):
    #     for record in self:
    #         record.current_stock = record.id.with_context(
    #             {"to_date": fields.Date.today()},).qty_available

    def button_change_roadmap(self):
        return {
            'name': "Change Roadmap",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'bull.change.roadmap.wizard',
            'view_id': self.env.ref('roadmap_conf.view_bull_change_roadmap_wizard_form').id,
            'target': 'new',
            'context': {
                'default_current_roadmap_id': self.roadmap_id.id if self.roadmap_id else False,
                'default_current_roadmap_start_date': self.roadmap_start_date if self.roadmap_start_date else False,
                'default_current_roadmap_end_date': self.roadmap_end_date if self.roadmap_end_date else False,
                'default_animal_id': self.id,
            },
        }

    # @api.onchange('roadmap_id')
    # def _change_history(self):
    #     for record in self:
    #         record.roadmap_end_date = fields.Date.today()
    #         road_map_history = self.env['animal.roadmap.history'].sudo()
    #         road_map_history.create({
    #             'animal_id': record.id,
    #             'roadmap_id': record.roadmap_id,
    #             'start_date': record.roadmap_end_date,
    #             'end_date': record.roadmap_end_date,
    #         })




class AnimalRoadmapHistory(models.Model):
    _name = 'animal.roadmap.history'

    animal_id = fields.Many2one('animal.profile', string='Animal', tracking=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', tracking=True)
    start_date = fields.Date(string='Roadmap Start Date', default=fields.Date.today())
    end_date = fields.Date(string='Roadmap End Date')


class RoadmapConf(models.Model):
    _name = 'misl.roadmap'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Roadmap configuration for brac Ai'

    name = fields.Char(string='Name', required=True, tracking=True)
    code = fields.Char(string='Roadmap Code', required=True, copy=False, readonly=True, index=True, default='New',
                       store=True, tracking=True)

    zone_id = fields.Many2one('misl.zone', string='Zone', tracking=True)
    region_ids = fields.One2many('misl.region', 'roadmap_id', domain="""[('zone_id','=',zone_id)]""", string='Regions', tracking=True)
    district_ids = fields.One2many('misl.district', 'roadmap_id', string='Districts', tracking=True)
    # division_ids = fields.One2many('misl.division', 'roadmap_id', string='Division')

    zsm_id = fields.Many2one('hr.employee', string='ZSM', related='zone_id.zsm_id', store=True, tracking=True)

    # bull_information_ids = fields.One2many('animal.profile', 'roadmap_id', string='Bull Information')
    total_semen_straw = fields.Integer(string='Total Semen Straw', compute='_compute_total_semen_straw', store=True, tracking=True)
    animal_profile_ids = fields.One2many('animal.profile', 'roadmap_id', string='Animal Profiles', tracking=True)

    @api.model
    def create(self, vals):
        if vals.get('code', 'New') == 'New':
            vals['code'] = self.env['ir.sequence'].next_by_code('misl.roadmap.sequence') or 'New'
        return super(RoadmapConf, self).create(vals)

    @api.depends('zone_id')
    def _compute_zsm_id(self):
        for record in self:
            record.zsm_id = record.zone_id.zsm_id if record.zone_id else False

    @api.depends('region_ids')
    def _compute_rsm_ids(self):
        for record in self:
            record.rsm_ids = record.region_ids.mapped('rsm_id')

    @api.depends('animal_profile_ids.onhand_qty')
    def _compute_total_semen_straw(self):
        for record in self:
            record.total_semen_straw = sum(line.production_lot_id.product_qty for line in record.animal_profile_ids)
            for bulls in record.animal_profile_ids:
                road_map_history = self.env['animal.roadmap.history'].sudo()
                road_map_history.create({
                    'animal_id': bulls.id,
                    'roadmap_id': record.id,
                    'start_date': bulls.roadmap_end_date,
                    'end_date': bulls.roadmap_end_date,
                })
