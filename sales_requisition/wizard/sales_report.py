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
    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Center(ASC)s')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    remarks = fields.Text(string='Remarks')
    # product_category_ids = fields.Many2many(
    #     'product.category', string='Product Categories',
    #     help="Select product categories to apply this report."
    # )
    product_ids = fields.Many2many(
        'product.product', string='Products',
        help="Select specific products to apply this incentive rule."
    )

    is_details = fields.Boolean(string="Is Details", help="Is Detailed report", default=False)
    is_summary = fields.Boolean(string="Is Summary", help="Is Summary report", default=False)
    detail_type = fields.Selection(
        [('asc', 'ASC'), ('aisp', 'AISP'), ('product', 'Product')],
        string="Detail Type",
        required=False,
        default='asc',
        help="Select the type of detail to show in the report"
    )

    report_type = fields.Selection(
        [('none', 'None'), ('weekly', 'Weekly'), ('monthly', 'Monthly')],
        string="Report Type",
        required=True,
        default='monthly',
        help="Select the type of report to generate"
    )

    @api.onchange('is_details', 'is_summary')
    def _onchange_report_flags(self):
        if self.is_details or self.is_summary:
            self.report_type = 'none'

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

        # if self.product_category_ids:
        #     domain.append(('order_line.product_id.categ_id', 'in', self.product_category_ids.ids))
        if self.product_ids:
            domain.append(('order_line.product_id', 'in', self.product_ids.ids))

        # Fetch sale orders based on the filtered domain
        sale_orders = self.env['sale.order'].search(domain)

        # If `is_details` is selected, return sale order details based on `detail_type`
        partner_name_map = {partner.aisp_id: partner.name for partner in self.env['res.partner'].search([])}
        # if self.is_details:
        if self.is_details or self.is_summary:

            detail_report_data = []
            serial_no = 1

            # For `product_details` type, directly group by product
            if self.detail_type == 'product':
                # Group sales orders by product only
                product_grouped_data = defaultdict(list)
                for order in sale_orders:
                    for line in order.order_line:
                        # Check product and category filters
                        product_id_jss = self.env['ir.config_parameter'].sudo().get_param(
                            'joint_saving_scheme.jss_product_id')
                        insurance_product = self.env['ir.config_parameter'].sudo().get_param(
                            'insurance_premium.insurance_product_id')
                        if line.product_id.id in (int(product_id_jss), int(insurance_product)):
                            continue
                        if (not self.product_ids or line.product_id in self.product_ids):
                            product_grouped_data[line.product_id.display_name].append(
                                (order, line))  # Group by product_name

                # Iterate through product-wise grouped data
                summery_list = []
                product_summery_dict = {}
                for product_name, order_lines in product_grouped_data.items():
                    product_total_qty = 0  # Total quantity for the current product group
                    product_total_amount = 0  # Total amount for the current product group

                    for order, line in order_lines:
                        detail_row = {}
                        # Prepare detail row for each order line
                        if self.is_details:
                            detail_row = {
                                'serial_no': serial_no,
                                'order_id': order.name,
                                'date_order': order.date_order,
                                'zone': order.asc_id.zone_id.name if order.asc_id.zone_id else 'N/A',
                                'region': order.asc_id.region_id.name if order.asc_id.region_id else 'N/A',
                                'asc_name': order.asc_id.name if order.asc_id else 'N/A',
                                'aisp_name': order.partner_id.name if order.partner_id else 'N/A',
                                'product_name': product_name,
                                'product_qty': line.product_uom_qty,
                                'unit_price': line.price_unit,
                                'total_price': line.price_subtotal,
                                'detail_level': 'Product Details'
                            }
                        elif self.is_summary:
                            if order.asc_id not in product_summery_dict:

                                product_summery_dict[order.asc_id] = {}
                            if product_name not in product_summery_dict[order.asc_id]:
                                product_summery_dict[order.asc_id][product_name] = {}
                                product_summery_dict[order.asc_id][product_name][
                                    'product_name'] = f'Total Sales for {product_name}'
                                product_summery_dict[order.asc_id][product_name]['product_qty'] = 0
                                product_summery_dict[order.asc_id][product_name]['total_price'] = 0

                            product_summery_dict[order.asc_id][product_name][
                                'product_qty'] += line.product_uom_qty
                            product_summery_dict[order.asc_id][product_name][
                                'total_price'] += line.price_subtotal

                        # Append detail row
                        detail_report_data.append(detail_row)

                        # Increment totals for the product
                        product_total_qty += line.product_uom_qty
                        product_total_amount += line.price_subtotal
                        serial_no += 1

                    # Optionally, add a total row for the current product (Remove this block if not needed)
                    if self.detail_type == 'product':
                        product_total_row = {
                            'serial_no': 'Total',
                            'order_id': '',
                            'date_order': '',
                            'zone': order.asc_id.zone_id.name if order.asc_id.zone_id else 'N/A',
                            'region': order.asc_id.region_id.name if order.asc_id.region_id else 'N/A',
                            'asc_name': order.asc_id.name if order.asc_id else 'N/A',
                            'aisp_name': '',
                            'product_name': f'Total Sales for {product_name}',
                            'product_qty': product_total_qty,
                            'unit_price': '',
                            'total_price': product_total_amount,
                            'detail_level': 'Product Details Total'
                        }
                        detail_report_data.append(product_total_row)

                    # elif self.detail_type == 'aisp' and self.is_summary:
                if self.is_summary and self.detail_type == 'product':
                    sum_dict_core = {'serial_no': 'Total',
                                     'order_id': '',
                                     'date_order': '',
                                     'detail_level': 'Product Details Total',
                                     'aisp_name': '',
                                     'unit_price': ''}
                    for asc_id, product_data in product_summery_dict.items():
                        for product_name, total_data in product_data.items():
                            sum_dict = {**sum_dict_core, 'asc_name': asc_id.name,
                                        'zone': asc_id.zone_id.name if asc_id.zone_id else 'N/A',
                                        'region': asc_id.region_id.name if asc_id.region_id else 'N/A',
                                        'product_name': f'Total Sales for {product_name}',
                                        'product_qty': total_data['product_qty'],
                                        'total_price': total_data['total_price']
                                        }
                            summery_list.append(sum_dict)

                    return {
                        'data': summery_list
                    }
                return {
                    'data': detail_report_data
                }
                # return detail_report_data


            # If detail type is not `product_details`, use the existing grouping by zone, region, asc, and aisp
            else:
                # Group sales orders by zone, region, asc, and aisp
                grouped_orders = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(list))))
                for order in sale_orders:
                    zone = order.asc_id.zone_id.name if order.asc_id.zone_id else 'N/A'
                    region = order.asc_id.region_id.name if order.asc_id.region_id else 'N/A'
                    asc_name = order.asc_id.name if order.asc_id else 'N/A'
                    aisp_name = order.partner_id.name if order.partner_id else 'N/A'
                    grouped_orders[zone][region][asc_name][aisp_name].append(order)

                # Handle different detail types (`asc`, `aisp`, `product`)
                for zone, region_data in grouped_orders.items():
                    for region, asc_data in region_data.items():
                        for asc_name, aisp_data in asc_data.items():
                            asc_total_qty = 0  # Total quantity for the current ASC group
                            asc_total_amount = 0  # Total amount for the current ASC group

                            for aisp_name, orders in aisp_data.items():
                                aisp_total_qty = 0  # Total quantity for the current AISP group
                                aisp_total_amount = 0  # Total amount for the current AISP group

                                # Iterate through each order in the grouped orders
                                for order in orders:
                                    for line in order.order_line:
                                        if (not self.product_ids or line.product_id in self.product_ids):

                                            product_id_jss = self.env['ir.config_parameter'].sudo().get_param(
                                                'joint_saving_scheme.jss_product_id')
                                            insurance_product = self.env['ir.config_parameter'].sudo().get_param(
                                                'insurance_premium.insurance_product_id')
                                            if line.product_id.id in (int(product_id_jss), int(insurance_product)):
                                                continue
                                            # Prepare detail row based on `detail_type`
                                            if self.is_details:
                                                detail_row = {
                                                    'serial_no': serial_no,
                                                    'order_id': order.name,
                                                    'date_order': order.date_order,
                                                    'zone': zone,
                                                    'region': region,
                                                    'asc_name': asc_name,
                                                    'aisp_name': aisp_name,
                                                    'product_name': line.product_id.name,
                                                    'product_qty': line.product_uom_qty,
                                                    'unit_price': line.price_unit,
                                                    'total_price': line.price_subtotal,
                                                }
                                            elif self.is_summary:
                                                detail_row = {}

                                            # Modify the detail_row based on the selected `detail_type`
                                            if self.detail_type == 'asc' and not self.is_summary:
                                                detail_row['detail_level'] = 'ASC'
                                            elif self.detail_type == 'aisp' and not self.is_summary:
                                                detail_row['detail_level'] = 'AISP'
                                            elif self.detail_type == 'product' and not self.is_summary:
                                                detail_row['detail_level'] = 'Product'

                                            detail_report_data.append(detail_row)

                                            # Increment totals for ASC and AISP only if detail type is not `product`
                                            if self.detail_type != 'product':
                                                asc_total_qty += line.product_uom_qty
                                                asc_total_amount += line.price_subtotal
                                                aisp_total_qty += line.product_uom_qty
                                                aisp_total_amount += line.price_subtotal

                                            # Increase serial number for every row
                                            serial_no += 1

                                # If detail type is `aisp`, add the AISP total row
                                if self.detail_type == 'aisp':
                                    aips_total_row = {
                                        'serial_no': 'Total',
                                        # Set serial number as 'Total' to indicate it's a summary row
                                        'order_id': '',
                                        'date_order': '',
                                        'zone': zone,
                                        'region': region,
                                        'asc_name': asc_name,
                                        'aisp_name': aisp_name,
                                        'product_name': 'Total Sales for AISP',
                                        'product_qty': aisp_total_qty,
                                        'unit_price': '',
                                        'total_price': aisp_total_amount,
                                        'detail_level': 'AISP Total'
                                    }
                                    detail_report_data.append(aips_total_row)

                            # If detail type is `asc`, add the ASC total row
                            if self.detail_type == 'asc':
                                asc_total_row = {
                                    'serial_no': 'Total',  # Set serial number as 'Total' to indicate it's a summary row
                                    'order_id': '',
                                    'date_order': '',
                                    'zone': zone,
                                    'region': region,
                                    'asc_name': asc_name,
                                    'aisp_name': '',
                                    'product_name': 'Total Sales for ASC',
                                    'product_qty': asc_total_qty,
                                    'unit_price': '',
                                    'total_price': asc_total_amount,
                                    'detail_level': 'ASC Total'
                                }
                                detail_report_data.append(asc_total_row)

            return {'data': detail_report_data}

        # Continue with existing aggregated report logic if `is_details` is not selected
        # Get all months or weeks between from_date and to_date
        months_in_range = self._get_months_in_range(self.from_date, self.to_date)

        # Initialize aggregated data structures
        aggregated_data = defaultdict(lambda: defaultdict(lambda: defaultdict(
            lambda: defaultdict(lambda: defaultdict(
                lambda: defaultdict(lambda: defaultdict(lambda: [0, 0])))))))  # Weekly sales structure
        monthly_totals = defaultdict(
            lambda: defaultdict(lambda: defaultdict(
                lambda: defaultdict(
                    lambda: defaultdict(lambda: defaultdict(lambda: [0, 0]))))))  # Monthly totals initialized to 0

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
                    # 'aisp_name': customer_name,
                    'aisp_id': order.partner_id.aisp_id,
                    'sales_day': sales_day
                }

            for line in order.order_line:
                # Filter products based on selected categories or specific products
                if (not self.product_ids or line.product_id in self.product_ids):
                    product_id = line.product_id.id
                    # product_name = line.product_id.display_name
                    aisp_name = line.order_id.partner_id.name if line.order_id.partner_id else 'N/A'
                    aisp_id = line.order_id.partner_id.aisp_id if line.order_id.partner_id else 'N/A'
                    product_qty = line.product_uom_qty
                    order_date = line.order_id.date_order.date()
                    subtotal = line.price_subtotal
                    product_id_jss = self.env['ir.config_parameter'].sudo().get_param(
                        'joint_saving_scheme.jss_product_id')
                    insurance_product = self.env['ir.config_parameter'].sudo().get_param(
                        'insurance_premium.insurance_product_id')
                    if line.product_id.id in (int(product_id_jss), int(insurance_product)):
                        continue
                    # Aggregate data for the corresponding report type
                    for month_name, (start, end) in months_in_range.items():
                        if month_name not in monthly_totals[zone][region][asc_name][aisp_id]:
                            monthly_totals[zone][region][asc_name][aisp_id][month_name] = [0, 0]
                        if start <= order_date <= end:
                            # For both weekly and monthly reports, accumulate monthly totals
                            monthly_totals[zone][region][asc_name][aisp_id][month_name][0] += product_qty
                            monthly_totals[zone][region][asc_name][aisp_id][month_name][1] += subtotal

                            # For weekly report, segment the month into weeks based on sales_day
                            if self.report_type == 'weekly':
                                weeks = self._segment_weeks_by_sales_day(start, end, sales_day)
                                for week_num, (week_start, week_end) in weeks.items():
                                    week_key = f'week{week_num}'
                                    if week_key not in aggregated_data[zone][region][asc_name][aisp_id][month_name]:
                                        aggregated_data[zone][region][asc_name][aisp_id][month_name][week_key] = [0, 0]
                                    if week_start <= order_date <= week_end:
                                        aggregated_data[zone][region][asc_name][aisp_id][month_name][week_key][
                                            0] += product_qty
                                        aggregated_data[zone][region][asc_name][aisp_id][month_name][week_key][
                                            1] += subtotal

        # Flatten the aggregated data into a list for the final report
        final_report_data = []
        serial_no = 1
        all_months = list(months_in_range.keys())  # E.g., ['June', 'July', 'August', etc.]
        month_week_index = {}
        if self.report_type == 'weekly':
            # Create a dictionary to store month and week data for each product
            product_weekly_data = defaultdict(lambda: defaultdict(
                lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))))))

            # Populate product_weekly_data with the aggregated sales quantities
            full_week_list = {month_name: list(self._segment_weeks_by_sales_day(start, end, 'mon').keys())
                              for month_name, (start, end) in months_in_range.items()}
            formatted_month_data = {}
            for month in full_week_list:
                formatted_month_data[month] = {}
                for week in range(1, 6):
                    week_key = f"week{week}"
                    if week_key not in formatted_month_data[month]:
                        formatted_month_data[month][week_key] = {
                            'product_qty': 0,
                            'sale_amount': 0
                        }
            for zone, region_data in aggregated_data.items():
                for region, asc_data in region_data.items():
                    for asc_name, aisps in asc_data.items():
                        for aisp_id, months in aisps.items():
                            for month_name, weeks in months.items():
                                if month_name not in month_week_index:
                                    month_week_index[month_name] = []

                                for week in range(1, 6):
                                    week_key = f"week{week}"
                                    if week_key not in month_week_index[month_name]:
                                        month_week_index[month_name].append(week_key)

                                for week_num, products in weeks.items():
                                    week_key = week_num
                                    # Create a detailed row for each week
                                    week_row = {
                                        'serial_no': serial_no,
                                        'zone': zone,
                                        'region': region,
                                        'asc_name': asc_name,
                                        'aisp_name': partner_name_map.get(aisp_id),
                                        'aisp_id': aisp_id,
                                        'month': month_name,
                                        'week': week_key,
                                        'product_qty': products[0],
                                        'sale_amount': products[1]
                                        # Default to 0 if week has no sales
                                    }
                                    serial_no += 1
                                    formatted_month_data[month_name][week_key] = {
                                        'product_qty': week_row['product_qty'],
                                        'sale_amount': week_row['sale_amount']
                                    }

                                    # Add the row with month data for the AISP

                                row = {
                                    'serial_no': serial_no,
                                    'zone': zone,
                                    'region': region,
                                    'asc_name': asc_name,
                                    'aisp_name': partner_name_map.get(aisp_id),
                                    'aisp_id': aisp_id,
                                    'month_data': formatted_month_data
                                }
                                for month, week_data in formatted_month_data.items():
                                    for week, sales_data in week_data.items():
                                        row[f'{month}_{week}'] = sales_data
                                final_report_data.append(row)

        else:
            # Get all months in the selected date range

            # Iterate through the monthly_totals data structure to prepare the report
            total_month_data = {month: {'product_qty': 0, 'sale_amount': 0} for month in all_months}

            for zone, region_data in monthly_totals.items():
                for region, asc_data in region_data.items():
                    for asc_name, aisps in asc_data.items():
                        # Dictionary to hold AISP-wise aggregated data across all months
                        aisp_monthly_data = defaultdict(
                            lambda: defaultdict(lambda: {'product_qty': 0, 'sale_amount': 0}))

                        # Populate `aisp_monthly_data` with actual sales data for each AISP
                        for aisp_id, months in aisps.items():
                            for month_name, quantities in months.items():
                                # Aggregate the monthly data into `aisp_monthly_data` for each AISP
                                aisp_monthly_data[aisp_id][month_name]['product_qty'] += quantities[0]
                                aisp_monthly_data[aisp_id][month_name]['sale_amount'] += quantities[1]

                        # total initialize:
                        # total_month_data = {month: {'product_qty': 0, 'sale_amount': 0} for month in all_months if month not in aisp_monthly_data.values()}

                        # Format each AISP's data for the report
                        for aisp_id, month_data in aisp_monthly_data.items():
                            # Create a row for each AISP with aggregated data for each month
                            row = {
                                'serial_no': serial_no,
                                'zone': zone,
                                'region': region,
                                'asc_name': asc_name,
                                'aisp_name': partner_name_map.get(aisp_id),
                                'aisp_id': aisp_id,
                                'month_data': {}  # Initialize month data for each AISP
                            }

                            # Ensure all months are present in the `month_data` dictionary

                            for month_name in all_months:
                                # If a month has no sales data for this AISP, set it to 0
                                if month_name not in month_data:
                                    month_data[month_name] = {'product_qty': 0, 'sale_amount': 0}

                                # Populate `month_data` with each month's aggregated sales for this AISP
                                row['month_data'][month_name] = {
                                    'product_qty': month_data[month_name]['product_qty'],
                                    'sale_amount': month_data[month_name]['sale_amount']
                                }
                                # print("....month_name:",month_name, "month-product_qty:", row['month_data'][month_name]['product_qty'])
                                # total row wise for each month :
                                total_month_data[month_name]['product_qty'] += row['month_data'][month_name][
                                    'product_qty']
                                total_month_data[month_name]['sale_amount'] += row['month_data'][month_name][
                                    'sale_amount']

                            #
                            for month_name in all_months:
                                row['month_data'][month_name]['total_product_qty'] = total_month_data[month_name][
                                    'product_qty']
                                row['month_data'][month_name]['total_sale_amount'] = total_month_data[month_name][
                                    'sale_amount']

                                # print("### month_name:", month_name, "total_month-product_qty:",  row['month_data'][month_name]['total_product_qty'])

                            # Append the formatted row for each AISP to the final report
                            final_report_data.append(row)
                            serial_no += 1

        return {'data': final_report_data, 'month_index': month_week_index, 'is_summary': self.is_summary,
                'is_details': self.is_details}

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
        if self.report_type != 'weekly' and self.is_details == False and self.is_summary == False:
            report = self.env.ref("sales_requisition.action_sales_order_report")
            data = self.action_fetch_data()
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

        # elif self.report_type != 'weekly' and self.is_details == True:
        elif self.report_type != 'weekly' and self.is_details == True or self.is_summary == True:
            report = self.env.ref("sales_requisition.action_detailed_monthly_sales_order_report")
            report.sudo().write({"report_type": report_type})
            data = self.action_fetch_data()
            return report.report_action(self)

        elif self.report_type == 'weekly' and self.is_details == False and self.is_summary == False:
            report = self.env.ref('sales_requisition.action_weekly_sales_order_report')
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

    def print_pdf_report(self):
        if self.report_type != 'weekly' and self.is_details == False and self.is_summary == False:
            report = self.env.ref("sales_requisition.action_sales_order_report")
            report.sudo().write({"report_type": "qweb-pdf"})
            data = self.action_fetch_data()
            # return report.report_action(self, data=data)
            return report.report_action(self)

        elif self.report_type != 'weekly' and self.is_details == True or self.is_summary == True:
            report = self.env.ref("sales_requisition.action_detailed_monthly_sales_order_report")
            report.sudo().write({"report_type": "qweb-pdf"})
            data = self.action_fetch_data()
            # return report.report_action(self, data=data)
            return report.report_action(self)

        elif self.report_type == 'weekly' and self.is_details == False and self.is_summary == False:
            report = self.env.ref('sales_requisition.action_weekly_sales_order_report')
            report.sudo().write({"report_type": "qweb-pdf"})
            data = self.action_fetch_data()
            # return report.report_action(self, data=data)
            return report.report_action(self)

    # print excel-report(for SO - monthly only):
    def print_xlxs_report(self):
        if self.report_type == 'monthly' and self.is_details == False and self.is_summary == False:
            report = self.env.ref("sales_requisition.brac_sales_order_report_xl_action")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action

        # print excel-report(for SO - weekly only):
        elif self.report_type == 'weekly' and self.is_details == False and self.is_summary == False:
            report = self.env.ref("sales_requisition.brac_sales_order_weekly_report_xl_action")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action

        elif self.is_details == True:
            report = self.env.ref("sales_requisition.brac_detailed_sales_order_report_xl_action")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action

        elif self.is_summary == True:
            report = self.env.ref("sales_requisition.brac_detailed_summary_sales_order_report_xl_action")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action
