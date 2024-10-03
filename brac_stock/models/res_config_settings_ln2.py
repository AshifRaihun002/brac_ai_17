from odoo import api, fields, models


class ResConfigSettingsLiquidNitrogen(models.TransientModel):
    _inherit = 'res.config.settings'

    aisp_evaporation_loss = fields.Float(string='AISP Evaporation Loss',
                                         config_parameter='brac_stock.aisp_evaporation_loss')
    asc_evaporation_loss = fields.Float(string='ASC Evaporation Loss',
                                        config_parameter='brac_stock.asc_evaporation_loss')
    allocated_ln2_for_aisp = fields.Float(string='Allocated LN2 for AISP',
                                          config_parameter='brac_stock.allocated_ln2_for_aisp')
    allocated_ln2_for_asc = fields.Float(string='Allocated LN2 for ASC',
                                         config_parameter='brac_stock.allocated_ln2_for_asc')
