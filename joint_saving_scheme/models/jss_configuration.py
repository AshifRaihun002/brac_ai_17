from odoo import models, fields, api

class JSSConfiguration(models.TransientModel):
    _inherit = 'res.config.settings'

    eligible_years = fields.Integer(string='Number of Years for JSS eligibility')
    eligible_sales_quantity = fields.Integer(string='Quantity for JSS eligibility')
