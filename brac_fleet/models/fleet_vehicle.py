from odoo import api, fields, models


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    tax_token_expiry_date = fields.Date(string='Tax Token Expiry Date', tracking=True)
    fitness_expiry_date = fields.Date(string='Fitness Expiry Date', tracking=True)
    cost_maintenance_count = fields.Integer(string="Cost Maintenance", compute="_compute_cost_maintenance_count")

    def _compute_cost_maintenance_count(self):
        for rec in self:
            rec.cost_maintenance_count = self.env['cost.maintenance'].sudo().search_count(
                [('vehicle_id', '=', rec.id)])

    def button_cost_maintenance(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Cost Maintenance',
            'view_mode': 'tree,form',
            'res_model': 'cost.maintenance',
            'domain': [('vehicle_id', '=', self.id)],
            'context': dict(self._context),
        }