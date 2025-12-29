from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
from collections import defaultdict
from datetime import datetime, timedelta


class SalesRequisitionReportWizard(models.TransientModel):
    _name = 'sales.requisition.report.wizard'
    _description = 'Requisition Report Wizard'

    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    zone_ids = fields.Many2many('misl.zone', string='Zones')
    region_ids = fields.Many2many('misl.region', string='Regions')
    district_ids = fields.Many2many('misl.district', string='Districts')
    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Center(ASC)s')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    remarks = fields.Text(string='Remarks')
    product_category_ids = fields.Many2many(
        'product.category', string='Product Categories',
        help="Select product categories to apply this report."
    )
    product_ids = fields.Many2many(
        'product.product', string='Products',
        help="Select specific products to apply this incentive rule.",

    )
    product_template_ids = fields.Many2many(
        'product.template', string='Product ',
        help="Select specific products to apply this requisition.",
        domain="[('is_eligible_jss', '=', True)]"
    )
    is_details = fields.Boolean(string="Is Details", help="Is Detailed report")
    requisition_type = fields.Selection([
        ('semen_requisition', 'Semen Requisition'),
        ('material_saleable', 'Material Saleable'),
        ('material_non_saleable', 'Material Non Saleable')
    ], string='Requisition Type', default='semen_requisition', help="Filter by sales requisition type.", required=True)
    report_type = fields.Selection(
        [('weekly', 'Weekly'), ('monthly', 'Monthly')],
        string="Report Type",
        required=True,
        default='monthly',
        help="Select the type of report to generate"
    )

    @api.constrains
    def _check_to_date(self):
        for rec in self:
            if rec.to_date < rec.from_date:
                raise UserError('To Date should be greater than From Date')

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
        if self.requisition_type:
            domain.append(('type', '=', self.requisition_type))
        if self.product_category_ids:
            domain.append(('requisition_line_ids.product_id.categ_id', 'in', self.product_category_ids.ids))
        # if self.report_type == 'semen_requisition':
        if self.requisition_type == 'semen_requisition':
            if self.product_template_ids:
                domain.append(('requisition_line_ids.product_id', 'in', self.product_template_ids.ids))
        else:
            if self.product_ids:
                domain.append(('requisition_line_ids.product_variant_id', 'in', self.product_ids.ids))

        # Fetch requisitions based on the filtered domain
        requisitions = self.env['sales.requisition'].search(domain)

        # Prepare data for the report using nested dictionaries for grouping and aggregation
        months_in_range = self._get_months_in_range(self.from_date, self.to_date)
        aggregated_data = defaultdict(lambda: defaultdict(lambda: defaultdict(
            lambda: defaultdict(
                lambda: defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))))))  # Weekly structure initialized to 0
        monthly_totals = defaultdict(
            lambda: defaultdict(lambda: defaultdict(
                lambda: defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0])))))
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
            sales_day = requisition.asc_id.sales_day or 'mon'
            # Store ASC details for later use
            if asc_name not in asc_details:
                asc_details[asc_name] = {
                    'zone': zone,
                    'region': region,
                    'aisp_id': requisition.aisp_id.id,
                    'aisp_name': requisition.aisp_id.name,
                    'warehouse': warehouse.id,
                    'sales_day': sales_day
                }

            # for line in requisition.requisition_line_ids:
            #     # Filter products based on selected categories or specific products
            #     if (not self.product_category_ids or line.product_id.categ_id in self.product_category_ids) and \
            #             (not self.product_ids or line.product_id in self.product_ids):
            #         if self.requisition_type == 'semen_requisition':
            #             product_name = line.product_id.name
            #         else:
            #             product_name = line.product_variant_id.name
            #         product_qty = line.product_qty
            #         product_received_qty = line.received_qty
            #         product_distributed_qty = line.distribution_qty
            #         requisition_date = requisition.requisition_date

            for line in requisition.requisition_line_ids:
                # Filter products based on selected categories or specific products
                # if (not self.product_category_ids or line.product_id.categ_id in self.product_category_ids) and \
                #         (not self.product_ids or line.product_id in self.product_ids):
                product_name = False
                if self.requisition_type == 'semen_requisition':
                    if line.product_id:
                        if line.product_id.id not in self.product_template_ids.ids:
                            continue
                        if not self.product_template_ids or line.product_id.id in self.product_template_ids.ids:
                            product_name = line.product_id.name
                else:
                    if line.product_variant_id:
                        if line.product_variant_id.id not in self.product_ids.ids:
                            continue

                        if not self.product_ids or line.product_variant_id.id in self.product_ids.ids:
                            product_name = line.product_variant_id.name
                product_qty = line.product_qty
                product_received_qty = line.received_qty
                product_distributed_qty = line.distribution_qty
                requisition_date = requisition.requisition_date

                for month_name, (start, end) in months_in_range.items():
                    if start <= requisition_date <= end:
                        # Initialize monthly and weekly sales with 0 for all weeks and months
                        if f'{month_name}_sales' not in monthly_totals[zone][region][asc_name][product_name]:
                            monthly_totals[zone][region][asc_name][product_name][f'{month_name}_sales'] = [0, 0, 0,
                                                                                                           0]
                        # For both weekly and monthly reports, accumulate monthly totals
                        monthly_totals[zone][region][asc_name][product_name][f'{month_name}_sales'][
                            0] += product_qty
                        monthly_totals[zone][region][asc_name][product_name][f'{month_name}_sales'][
                            2] += product_received_qty
                        monthly_totals[zone][region][asc_name][product_name][f'{month_name}_sales'][
                            3] += product_distributed_qty
                        # monthly_totals[zone][region][asc_name][product_name][f'{month_name}_sales'][
                        #     1] += line.product_id.with_context(
                        #     from_date=start, to_date=end, warehouse=warehouse.id
                        # ).qty_available

                        if asc_details[asc_name]['warehouse']:
                            if self.requisition_type == 'semen_requisition':
                                stock = line.product_id.with_context(
                                    warehouse=asc_details[asc_name]['warehouse']
                                ).qty_available
                            else:
                                stock = line.product_variant_id.with_context(
                                    warehouse=asc_details[asc_name]['warehouse']
                                ).qty_available
                            monthly_totals[zone][region][asc_name][product_name][month_name][1] += stock

                        # aggregated_data[zone][region][asc_name][month_name] += product_qty
                        # For weekly report, segment the month into weeks based on sales_day
                    if self.report_type == 'weekly':
                        weeks = self._segment_weeks_by_sales_day(start, end, sales_day)
                        for week_num, (week_start, week_end) in weeks.items():
                            week_key = f'week{week_num}'
                            if week_key not in aggregated_data[zone][region][asc_name][product_name][month_name]:
                                aggregated_data[zone][region][asc_name][product_name][month_name][week_key] = [0, 0,
                                                                                                               0, 0]
                            if week_start <= requisition_date <= week_end:
                                aggregated_data[zone][region][asc_name][product_name][month_name][week_key][
                                    0] += product_qty
                                aggregated_data[zone][region][asc_name][product_name][month_name][week_key][
                                    2] += product_received_qty
                                aggregated_data[zone][region][asc_name][product_name][month_name][week_key][
                                    3] += product_distributed_qty
                                aggregated_data[zone][region][asc_name][product_name][month_name][week_key][
                                    1] += line.product_id.with_context(
                                    from_date=start, to_date=end, warehouse=warehouse.id
                                ).qty_available
                        if len(weeks) == 4:
                            aggregated_data[zone][region][asc_name][product_name][month_name]['week5'] = [0, 0,
                                                                                                          0, 0]

                # # Aggregate product quantity for each AISP
                # aggregated_data[zone][region][asc_name][product_name] += product_qty
                # asc_totals[asc_name] += product_qty
                # region_totals[region] += product_qty
                # zone_totals[zone] += product_qty
                #
                # # Compute opening stock for each product in the ASC's warehouse
                # opening_stock = line.product_id.with_context(
                #     from_date=self.from_date, to_date=self.to_date, warehouse=warehouse.id
                # ).qty_available
                #
                # # Add the opening stock to the final report data
                # row = {
                #     'serial_no': serial_no,
                #     'zone': zone,
                #     'region': region,
                #     'asc_name': asc_name,
                #     'aisp_id': asc_details[asc_name]['aisp_id'],
                #     'product_name': product_name,
                #     'product_quantity': product_qty,
                #     'opening_stock': opening_stock,  # Add opening stock for the product in the ASC's warehouse
                #     'asc_product_quantity': asc_totals[asc_name],  # Total for ASC
                #     'region_product_quantity': region_totals[region],  # Total for Region
                #     'zone_product_quantity': zone_totals[zone],  # Total for Zone
                # }
                # final_report_data.append(row)
                # serial_no += 1
        final_report_data = []
        serial_no = 1
        months_dict = {}
        row = {}
        if self.report_type == 'weekly':
            for zone, region_data in aggregated_data.items():
                for region, asc_data in region_data.items():
                    for asc_name, products in asc_data.items():
                        for product_name, months in products.items():
                            row = {
                                'serial_no': serial_no,
                                'zone': zone,
                                'region': region,
                                'asc_name': asc_name,
                                'aisp_name': asc_details[asc_name]['aisp_name'],
                                'aisp_id': asc_details[asc_name]['aisp_id'],
                                'product_name': product_name,
                                'asc_product_quantity': asc_totals[asc_name],  # Total for ASC
                                'region_product_quantity': region_totals[region],  # Total for Region
                                'zone_product_quantity': zone_totals[zone],  # Total for Zone
                            }

                            for month_name, weeks in months.items():
                                months_dict[month_name] = list(weeks.keys())
                                for week_num, product_qty in weeks.items():
                                    row.update({
                                        f'{month_name}_{week_num}_product_qty': product_qty[0],
                                        f'{month_name}_{week_num}_stock_qty': product_qty[1],
                                        f'{month_name}_{week_num}_received_qty': product_qty[2],
                                        f'{month_name}_{week_num}_distributed_qty': product_qty[3]
                                    })
                            final_report_data.append(row)
                            serial_no += 1
        else:
            for zone, region_data in monthly_totals.items():
                for region, asc_data in region_data.items():
                    for asc_name, products in asc_data.items():
                        for product_name, months in products.items():
                            row = {
                                'serial_no': serial_no,
                                'zone': zone,
                                'region': region,
                                'asc_name': asc_name,
                                'aisp_name': asc_details[asc_name]['aisp_name'],
                                'aisp_id': asc_details[asc_name]['aisp_id'],
                                'product_name': product_name,
                            }
                            for month_name, product_qty in months.items():
                                x = 0
                                months_dict.update({month_name: month_name})
                                row.update({

                                    f'{month_name}_product_qty': product_qty[0],
                                    f'{month_name}_stock_qty': product_qty[1],
                                    f'{month_name}_received_qty': product_qty[2],
                                    f'{month_name}_distributed_qty': product_qty[3]
                                })
                                # x += product_qty[0]
                                # row.update({month_name: x})
                            final_report_data.append(row)
                            serial_no += 1
        return {
            'data': final_report_data,
            'from_date': self.from_date,
            'to_date': self.to_date,
            'remarks': self.remarks,
            'month_data': months_dict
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
        try:
            if self.report_type == 'monthly':
                report = self.env.ref("sales_requisition.action_sales_requisition_monthly_wizard_report")
                report.sudo().write({"report_type": report_type})
                return report.report_action(self)
            elif self.report_type == 'weekly':
                report = self.env.ref("sales_requisition.action_sales_requisition_weekly_wizard_report")
                report.sudo().write({"report_type": report_type})
                return report.report_action(self)
        except Exception as e:
            raise UserError(f"Error generating report: {str(e)}")

    def print_pdf_report(self):
        try:
            if self.report_type == 'monthly':
                report = self.env.ref("sales_requisition.action_sales_requisition_monthly_wizard_report")
                report.sudo().write({"report_type": "qweb-pdf"})
                return report.report_action(self)
            elif self.report_type == 'weekly':
                report = self.env.ref("sales_requisition.action_sales_requisition_weekly_wizard_report")
                report.sudo().write({"report_type": "qweb-pdf"})
                return report.report_action(self)
        except Exception as e:
            raise UserError(f"Error generating PDF report: {str(e)}")

    def download_sr_excel_report(self):
        try:
            if self.report_type == 'monthly':
                report = self.env.ref("sales_requisition.brac_sales_requisition_monthly_excel_action")
                data = self.action_fetch_data()
                action = report.report_action(self, data)
                action.update({'close_on_report_download': True})
                return action
            elif self.report_type == 'weekly':
                report = self.env.ref("sales_requisition.brac_sales_requisition_weekly_excel_action")
                data = self.action_fetch_data()
                action = report.report_action(self, data)
                action.update({'close_on_report_download': True})
                return action
        except Exception as e:
            raise UserError(f"Error generating Excel report: {str(e)}")
