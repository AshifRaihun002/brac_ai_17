from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    # aisp_id = fields.Many2one('res.partner', string='AISP ID')

    def action_apply_insurance(self):
        insurance_product = self.env['ir.config_parameter'].sudo().get_param('insurance_premium.insurance_product_id')
        insurance_product_id = self.env['product.template'].sudo().browse(int(insurance_product))
        insurance_product_variant = insurance_product_id.product_variant_id
        if not (insurance_product_id and insurance_product_variant):
            raise ValidationError(_("Please configure an insurance product in the Sales settings."))

        insurance_line_vals = {
            'order_id': self.id,
            'product_id': insurance_product_variant.id,
            'name': insurance_product_variant.display_name,
            'product_uom_qty': 1,
            'product_uom': insurance_product_variant.uom_id.id,
            'price_unit': insurance_product_variant.lst_price,
        }
        self.order_line = [(0, 0, insurance_line_vals)]
