from odoo import models, fields, api


class Division(models.Model):
    _name = 'misl.division'
    _description = 'Division configuration in roadmap_conf'

    name = fields.Char(required=True)
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', required=False)
