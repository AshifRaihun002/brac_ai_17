from odoo import models, fields, api


class AnimalProfileResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    asset_model_id = fields.Many2one('account.asset', string='Asset Model', domain=[('state', '=', 'model')],
                                     config_parameter='brac_animal_profile.asset_model_id',
                                     help='Asset model used for Calf.')
