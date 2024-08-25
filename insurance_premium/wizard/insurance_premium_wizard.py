from odoo import models, fields, api


class SaleOrderInsuranceWizard(models.TransientModel):
    _name = 'sale.order.insurance.wizard'
    _description = 'Sale Order Insurance Wizard'

    insurance_product_id = fields.Many2one('product.template', string='Insurance Product',
                                           domain=[('is_insurance', '=', True)], required=True)

    def apply_insurance(self):
        sale_order_id = self.env.context.get('active_id')
        if sale_order_id:
            sale_order = self.env['sale.order'].browse(sale_order_id)
            insurance_line_vals = {
                'order_id': sale_order.id,
                'product_id': self.insurance_product_id.id,
                'name': self.insurance_product_id.name,
                'product_uom_qty': 1,
                'product_uom': self.insurance_product_id.uom_id.id,
                'price_unit': self.insurance_product_id.list_price,
            }
            sale_order.order_line = [(0, 0, insurance_line_vals)]
