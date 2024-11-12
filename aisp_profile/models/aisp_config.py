from odoo import models, fields, api


class AISPConfiguration(models.TransientModel):
    _inherit = 'res.config.settings'

    inactive_buffer_days = fields.Integer(string='Number of Days for Aisp Without Sales',
                                          config_parameter='aisp_profile.inactive_buffer_days')
