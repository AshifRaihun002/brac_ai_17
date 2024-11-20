from odoo import api, fields, models, _
from datetime import datetime, date, timedelta

from odoo.exceptions import UserError


class StockReportWizard(models.TransientModel):
    _name = 'stock.balance.report.wizard'
    _description = 'Stock balance Report Wizard'

    from_date = fields.Date(string='Date From', required=True)
    to_date = fields.Date(string="To Date", required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    # product_ids = fields.Many2many('product.product', string="Products", required=True)
    warehouse_ids = fields.Many2many("stock.warehouse", string="Warehouses", required=True)
    product_category_ids = fields.Many2many(
        'product.category', string='Product Categories',
        help="Select product categories to apply this report."
    )
    product_ids = fields.Many2many(
        'product.product', string='Products',
        help="Select specific products to apply this incentive rule.",
        domain="[('categ_id', 'in', product_category_ids)]"
    )

    def get_detailed_report_data(self):
        date_from = datetime.combine(self.from_date, datetime.min.time()) - timedelta(hours=6)
        date_to = datetime.combine(self.to_date, datetime.max.time()) - timedelta(hours=6)
        report_wa_dict = {}
        product_sudo = self.env['product.product'].sudo()
        product_domain = []
        if self.product_category_ids:
            product_domain.append(('categ_id', 'in', self.product_category_ids.ids))
        if self.product_ids:
            product_domain.append(('id', 'in', self.product_ids.ids))
        products = product_sudo.search(product_domain)
        for warehouse in self.warehouse_ids:
            if warehouse.name not in report_wa_dict:
                report_wa_dict[warehouse.name] = {'warehouse': warehouse.name, 'products': []}

        for product in products:
            opening_stock = product.with_context({"to_date": date_from, 'warehouse': warehouse.id}, ).qty_available
            closing_stock = product.with_context({"to_date": date_to, 'warehouse': warehouse.id}, ).qty_available
            # opening_price = self.env['stock.valuation.layer'].sudo().search([('')])
            rate = product.lst_price
            vr_location = self.env['stock.location'].sudo().search([('usage', '=', 'production')], limit=1)
            consumed_lines = self.env['stock.move.line'].sudo().search([('product_id', '=', product.id),
                                                                        ('date', '>=', date_from),
                                                                        ('date', '<=', date_to),
                                                                        ('location_dest_id', '=',
                                                                         vr_location.id),
                                                                        ('location_id', '=', warehouse.lot_stock_id.id),
                                                                        ('state', '=', 'done'),
                                                                        ('picking_type_id.code', '=', 'internal')])
            consumed_qty = sum(consumed_lines.mapped('quantity'))
            received_lines = self.env['stock.move.line'].sudo().search([('product_id', '=', product.id),
                                                                        ('date', '>=', date_from),
                                                                        ('date', '<=', date_to),
                                                                        ('location_dest_id', '=',
                                                                         warehouse.lot_stock_id.id),
                                                                        ('state', '=', 'done'),
                                                                        ('picking_type_id.code', '=', 'internal')])
            received_qty = sum(received_lines.mapped('quantity'))
            product_dict = {
                "product_id": product.id,
                "product_name": product.display_name,
                "opening_quantity": opening_stock,
                "consumed_quantity": consumed_qty,
                "received_quantity": received_qty,
                "closing_quantity": closing_stock,
                "opening_rate": rate,
                "consumed_rate": rate,
                "received_rate": rate,
                "closing_rate": rate,
                "opening_amount": rate * opening_stock,
                "consumed_amount": rate * consumed_qty,
                "received_amount": rate * received_qty,
                "closing_amount": rate * closing_stock,

            }

            # Append the product data to the corresponding warehouse
            report_wa_dict[warehouse.name]['products'].append(product_dict)
        response_list = list(report_wa_dict.values())

        return {
            'response_list': response_list
        }

    def preview_stock_balace_pdf(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_stock.action_brac_stock_balance_report")
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_stock_balace_pdf(self):
        report = self.env.ref("brac_stock.action_brac_stock_balance_report")
        report.sudo().write({"report_type": "qweb-pdf"})
        data = self.get_detailed_report_data()
        # return report.report_action(self, data)
        return report.report_action(self)
