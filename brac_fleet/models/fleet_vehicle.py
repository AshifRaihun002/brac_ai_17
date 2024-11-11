from odoo import api, fields, models


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    tax_token_expiry_date = fields.Date(string='Tax Token Expiry Date', tracking=True)
    fitness_expiry_date = fields.Date(string='Fitness Expiry Date', tracking=True)