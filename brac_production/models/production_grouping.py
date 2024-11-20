from odoo import api, fields, models


class ProductionGrouping(models.Model):
    _name = 'production.grouping'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Production Grouping'

    name = fields.Char(string="Name", required=True, index=True, help="Name of the Group", tracking=True)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    animal_ids = fields.Many2many('animal.profile', string="Bulls", help="Select the bulls for this group",
                                  tracking=True)
