from odoo import models, fields, api


class InsurancePremium(models.Model):
    _inherit = 'product.template'

    is_insurance = fields.Boolean(string='Is Insurance Product',
                                  help="Indicates if the product is an insurance product.")


class InsuranceResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    insurance_product_id = fields.Many2one(
        'product.product',
        string='Insurance Premium Product',
        domain=[('detailed_type', '=', 'service'), ('is_insurance', '=', True)],
        config_parameter='insurance_premium.insurance_product_id',
        help="Select the product used for insurance premiums."
    )
    aisp_insurance_price = fields.Float(
        string='AISP Insurance Premium Amount',
        config_parameter='insurance_premium.aisp_insurance_price',
        help="Set the amount for the aisp insurance premium."
    )
    brac_insurance_price = fields.Float(
        string='AISP Insurance Premium Amount',
        config_parameter='insurance_premium.brac_insurance_price',
        help="Set the amount for the brac insurance premium."
    )
