from odoo import models, fields, api


class BracRegion(models.Model):
    _name = 'misl.region'
    _description = 'Region configuration in roadmap_conf'

    name = fields.Char(required=True)
    rsm_id = fields.Many2one('hr.employee', string='RSM', required=True)
    zsm_id = fields.Many2one('hr.employee', related='zone_id.zsm_id', string='ZSM', required=True)
    zone_id = fields.Many2one('misl.zone', string='Zone', required=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', required=False)

    @api.onchange('zone_id')
    def _calculate_zone(self):
       if self.zone_id:
           self.zsm_id = self.zone_id.zsm_id
