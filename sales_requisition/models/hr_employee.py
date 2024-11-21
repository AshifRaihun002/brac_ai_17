from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    is_delivery_agent = fields.Boolean(string='Is Distribution Assistant', default=False, tracking=True)
    delivery_location_id = fields.Many2one('stock.location', string='Distribution Assistant Location', tracking=True)


class HrEmployeePublic(models.Model):
    _inherit = 'hr.employee.public'

    is_delivery_agent = fields.Boolean(string='Is Distribution Assistant', default=False, tracking=True)
    delivery_location_id = fields.Many2one('stock.location', string='Distribution Assistant Location', tracking=True)