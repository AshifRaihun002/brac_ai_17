from odoo import models, fields, api


class InsurancePremium(models.Model):
    _inherit = 'product.template'

    is_insurance = fields.Boolean(string='Is Insurance Product',
                                  help="Indicates if the product is an insurance product.")


class InsuranceResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    insurance_product_id = fields.Many2one(
        'product.template',
        string='Insurance Premium Product',
        domain=[('is_insurance', '=', True)],
        config_parameter='insurance_premium.insurance_product_id',
        help="Select the product used for insurance premiums."
    )
    insurance_product_price = fields.Float(
        string='Insurance Premium Amount',
        related='insurance_product_id.list_price',
        help="Set the price for the selected insurance premium product."
    )

    @api.onchange('insurance_product_price')
    def _onchange_insurance_product_price(self):
        if self.insurance_product_id and self.insurance_product_price:
            self.insurance_product_id.list_price = self.insurance_product_price
