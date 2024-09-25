from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    fleet_cost_maintenance_id = fields.Many2one('cost.maintenance', string='Fleet Cost Maintenance Ref')
