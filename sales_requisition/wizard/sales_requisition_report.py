from odoo import models, fields, api
from odoo.exceptions import ValidationError
from collections import defaultdict
from datetime import datetime, timedelta


class SalesRequisitionReportWizard(models.TransientModel):
    _name = 'sales.requisition.report.wizard'
    _description = 'Sales Requisition Report Wizard'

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
        help="Select specific products to apply this incentive rule.",
        domain="[('categ_id', 'in', product_category_ids), ('is_eligible_jss', '=', True)]"
    )
    is_details = fields.Boolean(string="Is Details", help="Is Detailed report")
    requisition_type = fields.Selection([
        ('semen_requisition', 'Semen Requisition'),
        ('material_saleable', 'Material Saleable'),
        ('material_non_saleable', 'Material Non Saleable')
    ], string='Requisition Type', help="Filter by sales requisition type.")

    def find_days_in_range(self, start_date, end_date, day):
        """Find the first occurrence of the given day in each week within the date range, grouped by month."""

        month_dict = {
            'mon': 0,
            'tue': 1,
            'wed': 2,
            'thu': 3,
            'fri': 4,
            'sat': 5,
            'sun': 6,
        }

        # Dictionary to store results grouped by month
        result = defaultdict(dict)

        day_of_week = month_dict.get(day.lower(), None)
        if day_of_week is None:
            raise ValidationError(
                "Invalid day of the week. Must be in the format 'mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'."
            )

        # Initialize the first occurrence of the day
        week_number = 1

        # Adjust start_date to the first occurrence of the target day of the week
        while start_date.weekday() != day_of_week:
            start_date += timedelta(days=1)

        # Loop through the date range and find the first occurrence of the day in each week
        while start_date <= end_date:
            month_name = start_date.strftime('%b').lower()  # Get the month name (e.g., 'sep', 'oct')
            week_key = f'week_{week_number}'  # Generate the week key (week_1, week_2, ...)

            if week_key in result[month_name]:  # Reset week number when a new month starts
                week_number = len(result[month_name]) + 1

            result[month_name][week_key] = start_date.strftime('%d/%m/%Y')
            week_number += 1

            # Move to the next week
            start_date += timedelta(days=7)

        return result

    def action_fetch_data(self):
        """Fetch requisition data, aggregate product quantities, and group by zone, region, asc, and aisp."""
        self.ensure_one()
        if self.from_date > self.to_date:
            raise ValidationError('The From Date must be earlier than the To Date.')

        # Define search domain based on the selected filters
        domain = [
            ('requisition_date', '>=', self.from_date),
            ('requisition_date', '<=', self.to_date),
            ('state', 'in', ['approved'])  # Only consider approved requisitions
        ]

        if self.zone_ids:
            domain.append(('asc_id.zone_id', 'in', self.zone_ids.ids))
        if self.region_ids:
            domain.append(('asc_id.region_id', 'in', self.region_ids.ids))
        if self.asc_ids:
            domain.append(('asc_id', 'in', self.asc_ids.ids))

        if self.product_category_ids:
            domain.append(('requisition_line_ids.product_id.categ_id', 'in', self.product_category_ids.ids))
        if self.product_ids:
            domain.append(('requisition_line_ids.product_id', 'in', self.product_ids.ids))
        if self.requisition_type:
            domain.append(('type', '=', self.requisition_type))

        # Fetch requisitions based on the filtered domain
        requisitions = self.env['sales.requisition'].search(domain)

        # Prepare data for the report using nested dictionaries for grouping and aggregation
        aggregated_data = defaultdict(lambda: defaultdict(lambda: defaultdict(
            lambda: defaultdict(float))))  # {zone: {region: {asc_name: {product_name: total_quantity}}}}
        asc_details = {}  # Store details for each ASC to use later
        asc_totals = defaultdict(float)  # Store ASC product totals {asc_name: total_qty}
        region_totals = defaultdict(float)  # Store Region product totals {region: total_qty}
        zone_totals = defaultdict(float)  # Store Zone product totals {zone: total_qty}

        final_report_data = []
        serial_no = 1

        for requisition in requisitions:
            zone = requisition.asc_id.zone_id.name if requisition.asc_id.zone_id else 'N/A'
            region = requisition.asc_id.region_id.name if requisition.asc_id.region_id else 'N/A'
            asc_name = requisition.asc_id.name if requisition.asc_id else 'N/A'
            warehouse = requisition.asc_id.warehouse_id  # Assuming ASC is linked to a warehouse

            # Store ASC details for later use
            if asc_name not in asc_details:
                asc_details[asc_name] = {
                    'zone': zone,
                    'region': region,
                    'aisp_id': requisition.aisp_id.id,
                    'warehouse': warehouse
                }

            for line in requisition.requisition_line_ids:
                # Filter products based on selected categories or specific products
                if (not self.product_category_ids or line.product_id.categ_id in self.product_category_ids) and \
                        (not self.product_ids or line.product_id in self.product_ids):
                    product_name = line.product_id.name
                    product_qty = line.product_qty

                    # Aggregate product quantity for each AISP
                    aggregated_data[zone][region][asc_name][product_name] += product_qty
                    asc_totals[asc_name] += product_qty
                    region_totals[region] += product_qty
                    zone_totals[zone] += product_qty

                    # Compute opening stock for each product in the ASC's warehouse
                    opening_stock = line.product_id.with_context(
                        from_date=self.from_date, to_date=self.to_date, warehouse=warehouse.id
                    ).qty_available

                    # Add the opening stock to the final report data
                    row = {
                        'serial_no': serial_no,
                        'zone': zone,
                        'region': region,
                        'asc_name': asc_name,
                        'aisp_id': asc_details[asc_name]['aisp_id'],
                        'product_name': product_name,
                        'product_quantity': product_qty,
                        'opening_stock': opening_stock,  # Add opening stock for the product in the ASC's warehouse
                        'asc_product_quantity': asc_totals[asc_name],  # Total for ASC
                        'region_product_quantity': region_totals[region],  # Total for Region
                        'zone_product_quantity': zone_totals[zone],  # Total for Zone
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
        report = self.env.ref("sales_requisition.action_sales_requisition_report")
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_pdf_report(self):
        report = self.env.ref("sales_requisition.action_sales_requisition_report")
        report.sudo().write({"report_type": "qweb-pdf"})
        data = self.action_fetch_data()
        return report.report_action(self, data=data)
