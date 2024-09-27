from odoo import models, fields, api
from odoo.exceptions import ValidationError
from collections import defaultdict
from datetime import datetime, timedelta


class SalesReportWizard(models.TransientModel):
    _name = 'sales.report.wizard'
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
        help="Select specific products to apply this incentive rule.",
        domain="[('categ_id', 'in', product_category_ids),('is_eligible_jss','=', True)]"
    )

    is_details = fields.Boolean(string="Is Details", help="Is Detailed report")

    report_type = fields.Selection(
        [('weekly', 'Weekly'), ('monthly', 'Monthly')],
        string="Report Type",
        required=True,
        default='monthly',
        help="Select the type of report to generate"
    )

    def action_fetch_data(self):
        """Fetch sales data, aggregate product quantities, and group by zone, region, asc, aisp, and month or week."""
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
        sale_orders = self.env['sale.order'].search(domain)

        # Get all months or weeks between from_date and to_date
        months_in_range = self._get_months_in_range(self.from_date, self.to_date)

        # Initialize aggregated data structures
        aggregated_data = defaultdict(lambda: defaultdict(lambda: defaultdict(
            lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: 0))))))  # Weekly sales structure
        monthly_totals = defaultdict(
            lambda: defaultdict(lambda: defaultdict(
                lambda: defaultdict(lambda: defaultdict(lambda: 0)))))  # Monthly totals initialized to 0

        asc_details = {}  # Store details for each ASC to use later

        for order in sale_orders:
            zone = order.asc_id.zone_id.name if order.asc_id.zone_id else 'N/A'
            region = order.asc_id.region_id.name if order.asc_id.region_id else 'N/A'
            asc_name = order.asc_id.name if order.asc_id else 'N/A'
            customer_name = order.partner_id.name if order.partner_id else 'N/A'
            sales_day = order.asc_id.sales_day or 'mon'  # Default to Monday if not set

            # Store ASC details for later use
            if asc_name not in asc_details:
                asc_details[asc_name] = {
                    'zone': zone,
                    'region': region,
                    'aisp_name': customer_name,
                    'aisp_id': order.partner_id.id,
                    'sales_day': sales_day
                }

            for line in order.order_line:
                # Filter products based on selected categories or specific products
                if (not self.product_category_ids or line.product_id.categ_id in self.product_category_ids) and \
                        (not self.product_ids or line.product_id in self.product_ids):
                    product_name = line.product_id.name
                    product_qty = line.product_uom_qty
                    order_date = line.order_id.date_order.date()
                    product_id_jss = self.env['ir.config_parameter'].sudo().get_param(
                        'joint_saving_scheme.jss_product_id')
                    insurance_product = self.env['ir.config_parameter'].sudo().get_param(
                        'insurance_premium.insurance_product_id')
                    if line.product_id.id in (int(product_id_jss), int(insurance_product)):
                        continue
                    # Aggregate data for the corresponding report type
                    for month_name, (start, end) in months_in_range.items():
                        if f'{month_name}_sales' not in monthly_totals[zone][region][asc_name]:
                            monthly_totals[zone][region][asc_name][f'{month_name}_sales'][product_name] = 0
                        if start <= order_date <= end:
                            # For both weekly and monthly reports, accumulate monthly totals

                            monthly_totals[zone][region][asc_name][f'{month_name}_sales'][product_name] += product_qty

                            # For weekly report, segment the month into weeks based on sales_day
                            if self.report_type == 'weekly':
                                weeks = self._segment_weeks_by_sales_day(start, end, sales_day)
                                for week_num, (week_start, week_end) in weeks.items():
                                    week_key = f'week{week_num}_sales'
                                    if week_key not in aggregated_data[zone][region][asc_name][month_name]:
                                        aggregated_data[zone][region][asc_name][month_name][week_key][product_name] = 0
                                    if week_start <= order_date <= week_end:
                                        aggregated_data[zone][region][asc_name][month_name][week_key][
                                            product_name] += product_qty

        # Flatten the aggregated data into a list for the final report
        final_report_data = []
        serial_no = 1
        months_dict = {}
        total_sales_per_month = defaultdict(lambda: 0)
        total_sales_per_week = defaultdict(lambda: 0)

        if self.report_type == 'weekly':
            for zone, region_data in aggregated_data.items():
                for region, asc_data in region_data.items():
                    for asc_name, months in asc_data.items():
                        for month_name, weeks in months.items():
                            months_dict[month_name] = list(weeks.keys())
                            for week_num, products in weeks.items():
                                for product_name, product_qty in products.items():
                                    row = {
                                        'serial_no': serial_no,
                                        'zone': zone,
                                        'region': region,
                                        'asc_name': asc_name,
                                        'aisp_name': asc_details[asc_name]['aisp_name'],
                                        'aisp_id': asc_details[asc_name]['aisp_id'],
                                        'month': month_name,
                                        'week': week_num,
                                        'product_name': product_name,
                                        'product_qty': product_qty
                                    }
                                    final_report_data.append(row)
                                    total_sales_per_week[week_num] += product_qty
                                    serial_no += 1
        else:
            for zone, region_data in monthly_totals.items():
                for region, asc_data in region_data.items():
                    for asc_name, months in asc_data.items():
                        for month_name, products in months.items():
                            x = 0
                            months_dict[month_name] = month_name
                            for product_name, product_qty in products.items():
                                row = {
                                    'serial_no': serial_no,
                                    'zone': zone,
                                    'region': region,
                                    'asc_name': asc_name,
                                    'aisp_name': asc_details[asc_name]['aisp_name'],
                                    'aisp_id': asc_details[asc_name]['aisp_id'],
                                    'month': month_name,
                                    'product_name': product_name,
                                    'product_qty': product_qty
                                }
                                x += product_qty
                                final_report_data.append(row)
                                total_sales_per_month[month_name] += product_qty
                                serial_no += 1
                            row[month_name] = x

        return {
            'data': final_report_data,
            'from_date': self.from_date,
            'to_date': self.to_date,
            'remarks': self.remarks,
            'month_data': months_dict,
            'total_sales_per_month': total_sales_per_month,
            'total_sales_per_week': total_sales_per_week
        }

    def _get_months_in_range(self, start_date, end_date):
        """Get the months between the start_date and end_date."""
        months = {}
        current_date = start_date.replace(day=1)
        while current_date <= end_date:
            month_name = current_date.strftime('%B').lower()  # Get full month name in lowercase
            next_month = (current_date.month % 12) + 1
            year = current_date.year if current_date.month != 12 else current_date.year + 1
            start_of_next_month = datetime(year, next_month, 1).date()
            months[month_name] = (current_date, min(end_date, start_of_next_month - timedelta(days=1)))
            current_date = start_of_next_month
        return months

    def _segment_weeks_by_sales_day(self, start_date, end_date, sales_day):
        """Segment the given month into weeks based on the ASC's sales day."""
        # Convert sales_day to an integer (0=Monday, 6=Sunday)
        sales_day_map = {
            'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5, 'sun': 6
        }
        sales_day_num = sales_day_map.get(sales_day.lower(), 0)  # Default to Monday if sales_day is not recognized

        # Calculate the first day of the week based on sales_day
        weeks = {}
        current_date = start_date
        week_num = 1

        while current_date <= end_date:
            # Adjust the start of the week to the sales_day
            while current_date.weekday() != sales_day_num:
                current_date += timedelta(days=1)

            week_start = current_date
            week_end = min(current_date + timedelta(days=6), end_date)
            weeks[week_num] = (week_start, week_end)
            current_date = week_end + timedelta(days=1)
            week_num += 1

        return weeks

    def preview_pdf_report(self, report_type: str = "qweb-html"):
        if self.report_type != 'weekly':
            report = self.env.ref("sales_requisition.action_sales_order_report")
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

        elif self.report_type == 'weekly':
            report = self.env.ref('sales_requisition.action_weekly_sales_order_report')
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

    def print_pdf_report(self):
        if self.report_type != 'weekly':
            report = self.env.ref("sales_requisition.action_sales_order_report")
            report.sudo().write({"report_type": "qweb-pdf"})
            data = self.action_fetch_data()
            return report.report_action(self, data=data)

        elif self.report_type == 'weekly':
            report = self.env.ref('sales_requisition.action_weekly_sales_order_report')
            report.sudo().write({"report_type": "qweb-pdf"})
            data = self.action_fetch_data()
            return report.report_action(self, data=data)
