from odoo import models, fields, api
from odoo.exceptions import ValidationError
import calendar
from datetime import datetime, date, time
from collections import defaultdict

class SalesReportWizard(models.TransientModel):
    _name = 'sales.requisition.report.wizard'
    _description = 'Sales Report Wizard'

    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    zone_ids = fields.Many2many('misl.zone', string='Zones')
    region_ids = fields.Many2many('misl.region', string='Regions')
    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Centers')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    remarks = fields.Text(string='Remarks')
    product_category_ids = fields.Many2many(
        'product.category', string='Product Categories',
        help="Select product categories to apply this report."
    )
    product_ids = fields.Many2many(
        'product.product', string='Products',
        help="Select specific products to apply this incentive rule. ",
        domain="[('categ_id', 'in', product_category_ids),('is_eligible_jss','=', True)]"
    )

    def action_fetch_data(self):
        """Fetch sales data, aggregate product quantities, and group by zone, region, asc, and aisp."""
        self.ensure_one()
        if self.from_date > self.to_date:
            raise ValidationError('The From Date must be earlier than the To Date.')

        # Define search domain based on the selected filters
        domain = [
            ('date_order', '>=', self.from_date),
            ('date_order', '<=', self.to_date),
            ('state', 'in', ['sale', 'done'])  # Only consider confirmed and done sales
        ]

        if self.zone_ids:
            domain.append(('asc_id.zone_id', 'in', self.zone_ids.ids))
        if self.region_ids:
            domain.append(('asc_id.region_id', 'in', self.region_ids.ids))
        if self.asc_ids:
            domain.append(('asc_id', 'in', self.asc_ids.ids))

        if self.product_category_ids:
            domain.append(('order_line.product_id.categ_id', 'in', self.product_category_ids.ids))
        if self.product_ids:
            domain.append(('order_line.product_id', 'in', self.product_ids.ids))

        # Fetch sale orders based on the filtered domain
        domain.append(('asc_id', '!=', None))
        sale_orders = self.env['sale.order'].search(domain)

        # Prepare data for the report using nested dictionaries for grouping and aggregation
        aggregated_data = defaultdict(lambda: defaultdict(float))  # {asc_name: {product_name: total_quantity}}
        asc_details = {}  # Store details for each ASC to use later

        for order in sale_orders:
            zone = order.asc_id.zone_id.name if order.asc_id.zone_id else 'N/A'
            region = order.asc_id.region_id.name if order.asc_id.region_id else 'N/A'
            asc_name = order.asc_id.name if order.asc_id else 'N/A'
            customer_name = order.partner_id.name if order.partner_id else 'N/A'

            # Store ASC details for later use
            if asc_name not in asc_details:
                asc_details[asc_name] = {
                    'zone': zone,
                    'region': region,
                    'aisp_name': customer_name,
                    'aisp_id': order.partner_id.id,
                }

            for line in order.order_line:
                # Filter products based on selected categories or specific products
                if (not self.product_category_ids or line.product_id.categ_id in self.product_category_ids) and \
                        (not self.product_ids or line.product_id in self.product_ids):
                    product_name = line.product_id.name
                    product_qty = line.product_uom_qty

                    # Aggregate product quantity for each AISP
                    aggregated_data[asc_name][product_name] += product_qty

        # Flatten the aggregated data into a list for the final report
        final_report_data = []
        serial_no = 1

        for asc_name, products in aggregated_data.items():
            for product_name, total_qty in products.items():
                # Create a row for each aggregated product quantity
                row = {
                    'serial_no': serial_no,
                    'zone': asc_details[asc_name]['zone'],
                    'region': asc_details[asc_name]['region'],
                    'aisp_name': asc_details[asc_name]['aisp_name'],
                    'aisp_id': asc_details[asc_name]['aisp_id'],
                    'product_name': product_name,
                    'product_quantity': total_qty,
                }
                final_report_data.append(row)
                serial_no += 1

        return {
            'data': final_report_data,
            'from_date': self.from_date,
            'to_date': self.to_date,
            'remarks': self.remarks,
        }

    def preview_pdf_report(self, report_type: str = "qweb-html"):
        report = self.env.ref("your_module_name.action_sales_order_report")
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_pdf_report(self):
        report = self.env.ref("your_module_name.action_sales_order_report")
        report.sudo().write({"report_type": "qweb-pdf"})
        data = self.action_fetch_data()
        return report.report_action(self, data=data)
