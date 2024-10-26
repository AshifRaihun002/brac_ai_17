from odoo import models, fields, api


class District(models.Model):
    _name = 'misl.district'
    _description = 'District configuration in roadmap_conf'

    name = fields.Char(required=True)
    # region_id = fields.Many2one('misl.region', string='Region', required=True)
    # division_id = fields.Many2one('misl.division', string='Division')
    region_id = fields.Many2one('misl.region', string='Region', required=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', required=False)
