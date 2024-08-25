# -*- coding: utf-8 -*-

from odoo import models, fields, api


class BullInformation(models.Model):
    _name = 'misl.bull_information'
    _description = 'Bull Information for Roadmap'

    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', ondelete='cascade')
    # bull_id = fields.Many2one('product.product', string='Bull', required=True)  # Assuming bulls are products
    breed = fields.Char(string='Breed', required=True)
    blood_percentage = fields.Float(string='Blood Percentage', required=True)
    quantity = fields.Integer(string='Quantity', required=True)
    entry_date = fields.Date(string='Entry Date', required=True)
    exit_date = fields.Date(string='Exit Date')

    ## will be change with bull mother hard


class RoadmapConf(models.Model):
    _name = 'misl.roadmap'
    _description = 'Roadmap configuration for brac Ai'

    name = fields.Char(string='Name', required=True)
    code = fields.Char(string='Roadmap Code', required=True, copy=False, readonly=True, index=True, default='New',
                       store=True)

    zone_id = fields.Many2one('misl.zone', string='Zone', compute='_compute_zone_id', store=True)
    region_ids = fields.One2many('misl.region', 'roadmap_id', string='Regions', store=True)
    district_ids = fields.One2many('misl.district', 'roadmap_id', string='Districts', store=True)
    division_ids = fields.One2many('misl.division', 'roadmap_id', string='Division', store=True)

    zsm_id = fields.Many2one('hr.employee', string='ZSM', related='zone_id.zsm_id', store=True)
    # rsm_ids = fields.One2many('hr.employee', 'roadmap_id', string='RSMs', compute='_compute_rsm_ids', store=True)
    # rsm_ids = fields.One2many('hr.employee', compute='_compute_rsm_ids', string='RSMs', store=True)

    bull_information_ids = fields.One2many('misl.bull_information', 'roadmap_id', string='Bull Information')

    total_semen_straw = fields.Integer(string='Total Semen Straw', compute='_compute_total_semen_straw', store=True)


    @api.model
    def create(self, vals):
        if vals.get('code', 'New') == 'New':
            vals['code'] = self.env['ir.sequence'].next_by_code('misl.roadmap.sequence') or 'New'
        return super(RoadmapConf, self).create(vals)

    @api.depends('region_ids')
    def _compute_zone_id(self):
        for record in self:
            zone = record.region_ids.mapped('zone_id')
            record.zone_id = zone and zone[0] or False

    # @api.depends('zone_id')
    # def _compute_region_ids(self):
    #     for record in self:
    #         if record.zone_id:
    #             record.region_ids = self.env['misl.region'].search([('zone_id', '=', record.zone_id.id)])
    #         else:
    #             record.region_ids = False

    @api.depends('zone_id')
    def _compute_zsm_id(self):
        for record in self:
            record.zsm_id = record.zone_id.zsm_id if record.zone_id else False

    @api.depends('region_ids')
    def _compute_rsm_ids(self):
        for record in self:
            record.rsm_ids = record.region_ids.mapped('rsm_id')

    # @api.depends('asc_ids_ids')
    # def _compute_asm_ids(self):
    #     for record in self:
    #         record.asm_ids = record.asc_ids_ids.mapped('asm_id')

    @api.depends('bull_information_ids')
    def _compute_total_semen_straw(self):
        for record in self:
            record.total_semen_straw = sum(line.quantity for line in record.bull_information_ids)
#     zone relationship computed
#     region_ids relationship computed
#     asc_ids relationship  computed
#     bull_ids relationship
#     asm_ids relationship
#     rsm_ids relationship
#     zsm_id relationship
