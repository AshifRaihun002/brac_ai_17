from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    is_delivery_agent = fields.Boolean(string='Is Delivery Agent', default=False, tracking=True)
    delivery_location_id = fields.Many2one('stock.location', string='Delivery Location', tracking=True)