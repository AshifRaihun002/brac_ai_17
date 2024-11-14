from odoo import api, fields, models, _
from odoo.exceptions import UserError


class CullingWizard(models.TransientModel):
    _name = "culling.wizard"
    _description = "Culling Wizard"

    sale_date = fields.Date(string="Date of Sale", required=True, default=fields.Date.context_today)
    partner_id = fields.Many2one('res.partner', string="Customer", required=True)
    animal_id = fields.Many2one('animal.profile', string="Animal", required=True)
    product_id = fields.Many2one('product.product', related="animal_id.product_id" , string="Product")
    price = fields.Float(string="Price", required=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True, tracking=True,
                                 default=lambda self: self.env.company)
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True)
    culling_id = fields.Many2one('animal.culling', string="Culling Reference")

    @api.model
    def default_get(self, fields_list):
        res = super(CullingWizard, self).default_get(fields_list)

        # Get animal_id and bull_station_id from context or any other logic you need
        animal_id = self.env.context.get('default_animal_id')
        if animal_id:
            animal = self.env['animal.profile'].sudo().browse(animal_id)
            res.update({
                'animal_id': animal.id,
                'bull_station_id': animal.bull_station_id.id,
                'culling_id': self.env.context.get('default_culling_id'),
            })
        return res

    def button_confirm(self):
        if not self.partner_id or not self.price:
            raise UserError("Customer and Price are required!")

        sale_order_vals = {
            'partner_id': self.partner_id.id,
            'culling_id': self.culling_id.id,
            'company_id': self.company_id.id,
            'date_order': self.sale_date if self.sale_date else fields.Date.context_today(self),
            'order_line': [(0, 0, {
                'product_id': self.product_id.id,
                'product_uom_qty': 1,  # Adjust this as per the logic
                'product_uom': self.product_id.uom_id.id,
                'price_unit': self.price,
            })],
        }

        sale_order = self.env['sale.order'].sudo().create(sale_order_vals)

        sale_order.culling_id = self.culling_id

        # Update the sale_order_id in the Animal Culling record
        self.culling_id.sale_order_id = sale_order.id

        # Optionally, you can return an action to open the sale order or close the wizard
        return {
            'name': 'Sale Order',
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': sale_order.id,
            'view_mode': 'form',
            'target': 'current',
        }