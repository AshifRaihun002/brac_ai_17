from odoo import models, fields, api


class BracZone(models.Model):
    _name = 'misl.zone'
    _description = 'Zone configuration in roadmap_conf'

    name = fields.Char(string="Zone Name", required=True)
    code = fields.Char(string="Zone Code", compute='_calculate_zone', required=True, readonly=True, store=True)
    zsm_id = fields.Many2one('hr.employee', string='ZSM', required=True)

    @api.depends('name')
    def _calculate_zone(self):
        if self.name:
            self.code = 'B' + str(self.name[0]).upper()
