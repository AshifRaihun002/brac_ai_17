from odoo import models, fields, api
from datetime import datetime


class StockWarehouseOrderpoint(models.Model):
    _inherit = 'stock.warehouse.orderpoint'

    @api.model
    def check_reordering_rules_and_notify(self):
        orderpoints = self.env['stock.warehouse.orderpoint'].search([])

        for orderpoint in orderpoints:
            product = orderpoint.product_id
            location = orderpoint.location_id
            warehouse = self.env['stock.warehouse'].sudo().search([('lot_stock_id', '=', location.id)], limit=1)
            stock_quantity = product.with_context({'warehouse': warehouse.id}).qty_available

            # Check if the stock is below the minimum quantity set in the reordering rule
            if stock_quantity < orderpoint.product_min_qty:
                mail_template = self.env.ref('brac_stock.brac_reordering_rule_email_template')
                if mail_template and warehouse:
                    for user in warehouse.responsible_user_ids:
                        mail_template.send_mail(orderpoint.id,
                                                email_values={'email_to': user.partner_id.email},
                                                force_send=True)
