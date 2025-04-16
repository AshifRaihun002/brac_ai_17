from odoo import models, fields, api
from odoo.exceptions import ValidationError
import calendar
from datetime import datetime, date, time
from dateutil.relativedelta import relativedelta


class CustomMonthSelection(models.Model):
    _name = 'custom.month.selection'
    _description = """Get selection of all months."""
    _sql_constraints = [
        ('unique_month', 'UNIQUE(name, month)',
         'A product can only have one target per month in a specific sales target.')
    ]
    name = fields.Char(string='Name')
    # month = fields.Selection(lambda self: self._get_month_selection())
    month = fields.Selection(selection='_get_month_selection', string='Month')

    @api.model
    def _get_month_selection(self):
        """Get selection of all months."""
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]


class SalesTargetWizard(models.TransientModel):
    _name = 'sales.target.wizard'
    _description = 'Sales Target Report Wizard'

    fiscal_year = fields.Many2one('account.fiscal.year', string='Fiscal Year', required=True)
    month_selection = fields.Many2many('custom.month.selection', string='Month')
    zone_ids = fields.Many2many('misl.zone', string='Zone')
    region_ids = fields.Many2many('misl.region', string='Region')  # Updated to correct label
    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Center')
    remarks = fields.Char(string="Remarks")
    report_type = fields.Selection(
        [('aisp', 'AISP Report'), ('asc', 'ASC Report'), ('product', 'Product Report')],
        string="Report Type",
        required=True,
        help="Select the type of report to generate"
    )
    asc_type = fields.Selection(
        [('weekly', 'Weekly'), ('monthly', 'Monthly')],
        string="ASC Report Type",
        required=True,
        default='monthly',
        help="Select the type of report to generate"
    )
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    is_details = fields.Boolean(string="Show Details", default=True)

    @api.model
    def _get_month_selection(self):
        """Get selection of all months."""
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]

    # def find_days_in_month(self, start_date_str, end_date_str, day_of_week, month):
    #     month_dict = {
    #         'mon': 0,
    #         'tue': 1,
    #         'wed': 2,
    #         'thu': 3,
    #         'fri': 4,
    #         'sat': 5,
    #         'sun': 6,
    #     }
    #     day_of_week = month_dict.get('day_of_week')
    #     if not day_of_week:
    #         raise ValidationError("Invalid day of week must be in the format 'mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'")
    #     start_date = datetime.strptime(start_date_str, "%m/%d/%Y")
    #     end_date = datetime.strptime(end_date_str, "%m/%d/%Y")
    #     days_in_month = []
    #
    #     current_date = start_date
    #     while current_date <= end_date:
    #         if current_date.month == month:
    #             for day in range(1, 32):
    #                 try:
    #                     date = datetime(current_date.year, month, day)
    #                     if date.weekday() == day_of_week:
    #                         days_in_month.append(date)
    #                 except ValueError:
    #                     continue
    #         if current_date.month == 12:
    #             current_date = datetime(current_date.year + 1, 1, 1)
    #         else:
    #             current_date = datetime(current_date.year, current_date.month + 1, 1)
    #
    #     return days_in_month

    def get_sales_achieved(self, month, product_id, week=None, aisp_id=None, asc_id=None):
        """
        Calculate achieved sales based on the fiscal year, month, and optionally the week.
        Aggregates sales orders for the specified fiscal year, month, and week if provided.

        Args:
            month (int): Month as an integer (1-12).
            week (str, optional): Week identifier (e.g., 'week1', 'week2'). Defaults to None.
            aisp_id (int, optional): AISP identifier if filtering by specific AISP. Defaults to None.
            asc_id (int, optional): ASC identifier if filtering by specific ASC. Defaults to None.

        Returns:
            float: Total achieved sales value for the specified criteria.
        """
        # Ensure fiscal year is specified
        if not self.fiscal_year:
            raise ValidationError("Fiscal year is required to calculate sales achieved.")

        # Get fiscal year start date
        fiscal_year_start_date = self.fiscal_year.date_from
        fiscal_year_end_date = self.fiscal_year.date_to

        # Calculate the specific year and date range for the month within the fiscal year
        from_date = datetime(fiscal_year_start_date.year, int(month), 1)
        # Adjust for the fiscal year if the fiscal year starts mid-year (e.g., July to June)
        # if fiscal_year_start_date.month > int(month):
        #     from_date = from_date.replace(year=fiscal_year_start_date.year + 1)
        to_date = from_date + relativedelta(day=31)  # Set to last day of the month

        # Check if the calculated dates fall within the fiscal year
        if from_date.date() < fiscal_year_start_date or to_date.date() > fiscal_year_end_date:
            raise ValidationError("The specified month is outside the range of the fiscal year.")

        # Define the domain filters for sale orders
        domain = [
            ('date_order', '>=', from_date),
            ('date_order', '<=', to_date),
            ('state', 'in', ['sale']),
        ]

        # Additional filters based on week, aisp_id, and asc_id
        if week:
            domain.append(('week_number', '=', week))
        if aisp_id:
            domain.append(('aisp_id', '=', aisp_id))
        if asc_id:
            domain.append(('asc_id', '=', asc_id.id))

        # Fetch relevant sale orders within the specified date range
        sale_orders = self.env['sale.order'].search(domain)

        total_achieved_quantity = 0.0

        # Iterate over each sale order and sum up quantities where product type == 'is_eligible_jss'
        for order in sale_orders:
            for line in order.order_line:
                if product_id == line.product_id.product_tmpl_id.id:
                    if line.product_id.is_eligible_jss:
                        total_achieved_quantity += line.product_uom_qty

        return total_achieved_quantity

    def action_fetch_data(self):
        """Fetch data dynamically for the selected months and report type."""
        sales_target_model = self.env['brac.sales.target']
        if self.fiscal_year and not self.month_selection:
            months_in_fiscal_year = []
            month_record = self.env['custom.month.selection'].search([])
            if month_record:
                months_in_fiscal_year.extend(month_record.ids)
            # self.month_selection = [(6, 0, months_in_fiscal_year)]
            self.write({'month_selection': [(6, 0, months_in_fiscal_year)]})

        # selected_months = self.month_selection
        selected_months = self.month_selection or self.env['custom.month.selection'].search([]).ids
        results = []
        selected_months_numbers = [int(month.month) for month in selected_months]
        # Define search domain based on the selected filters
        domain = [('state', '=', 'approved')]
        if self.fiscal_year:
            domain.append(('fiscal_year', '=', self.fiscal_year.id))  # Add fiscal year to domain
        if self.zone_ids:
            domain.append(('zone_id', 'in', self.zone_ids.ids))
        if self.region_ids:
            domain.append(('region_id', 'in', self.region_ids.ids))
        if self.asc_ids:
            domain.append(('asc_id', 'in', self.asc_ids.ids))
        len_of_weeks = {}
        if self.report_type == 'aisp':
            # Fetch data for AISP-wise report and group by Zone, Region, and ASC
            aisp_data = {}
            sl_no = 1  # Initialize serial number
            for sales_target in sales_target_model.search(domain):
                zone_name = sales_target.asc_id.zone_id.name if sales_target.asc_id.zone_id else 'No Zone'
                region_name = sales_target.asc_id.region_id.name if sales_target.asc_id.region_id else 'No Region'
                asc_name = sales_target.asc_id.name

                if zone_name not in aisp_data:
                    aisp_data[zone_name] = {}

                if region_name not in aisp_data[zone_name]:
                    aisp_data[zone_name][region_name] = {}

                month_records = {}
                for i in range(len(selected_months_numbers)):
                    month_name = calendar.month_name[selected_months_numbers[i]]
                    target_key = f'{month_name.lower()}_target'
                    achieve_key = f'{month_name.lower()}_achieve'
                    percent_key = f'{month_name.lower()}_percentage'
                    month_records[target_key] = 0
                    month_records[achieve_key] = 0
                    month_records[percent_key] = 0

                for line in sales_target.aisp_sales_target_line_ids:
                    line_data = {
                        'sl_no': sl_no,  # Serial number for each line
                        'zone': zone_name,
                        'region': region_name,
                        'asc_name': asc_name,
                        'target_data': [],
                        'remarks': self.remarks or '',

                        'total_target': 0,
                        'total_achieve': 0
                    }
                    for i in range(len(selected_months_numbers)):
                        month_name = calendar.month_name[selected_months_numbers[i]]
                        target_key = f'{month_name.lower()}_target'
                        achieve_key = f'{month_name.lower()}_achieve'
                        percent_key = f'{month_name.lower()}_percentage'
                        if not line_data.get('target_key'):
                            line_data[target_key] = 0
                        if not line_data.get('achieve_key'):
                            line_data[achieve_key] = 0
                        if not line_data.get('percent_key'):
                            line_data[percent_key] = 0

                        if int(line.month) == selected_months_numbers[i]:
                            if line.aisp_id.id not in aisp_data[zone_name][region_name]:
                                line_data['aisp_name'] = line.aisp_id.name
                                line_data['aisp_id'] = line.aisp_id.id
                                aisp_data[zone_name][region_name][line.aisp_id.id] = line_data
                                aisp_data[zone_name][region_name][line.aisp_id.id].update(**month_records)

                            target_value = line.target_value
                            achieved_value = line.target_achieved
                            aisp_data[zone_name][region_name][line.aisp_id.id][target_key] = target_value
                            aisp_data[zone_name][region_name][line.aisp_id.id][achieve_key] = achieved_value
                            # aisp_data[zone_name][region_name][line.aisp_id.id][percent_key] = (achieved_value / target_value) * 100 if target_value else 0
                            aisp_data[zone_name][region_name][line.aisp_id.id][percent_key] = (
                                                                                                      achieved_value / target_value) * 100 if target_value > 0 else 0

                            # if not line_data.get('total_target'):
                            #     line_data['total_target'] = target_value
                            # if not line_data.get('total_achieve'):
                            #     line_data['total_achieve'] = achieved_value
                            aisp_data[zone_name][region_name][line.aisp_id.id]['total_target'] += target_value
                            aisp_data[zone_name][region_name][line.aisp_id.id]['total_achieve'] += achieved_value

                            # aisp_data[zone_name][region_name][line.aisp_id.id].update(line_data)
                            sl_no += 1  # Increment serial number for each line

            for zone_name in sorted(aisp_data.keys()):
                for region_name in sorted(aisp_data[zone_name].keys()):
                    for line in aisp_data[zone_name][region_name].values():
                        results.append(line)

        elif self.report_type == 'asc':
            # Fetch data for ASC-wise report and group by Zone, Region, and ASC
            asc_data = {}
            sl_no = 1  # Initialize serial number
            for sales_target in sales_target_model.search(domain):

                asc_name = sales_target.asc_id.name
                roadmap = sales_target.asc_id.roadmap_id.name
                zone_name = sales_target.asc_id.zone_id.name if sales_target.asc_id.zone_id else 'No Zone'
                region_name = sales_target.asc_id.region_id.name if sales_target.asc_id.region_id else 'No Region'

                if zone_name not in asc_data:
                    asc_data[zone_name] = {}

                if region_name not in asc_data[zone_name]:
                    asc_data[zone_name][region_name] = []
                month_records = {}
                for i in range(len(selected_months_numbers)):
                    month_name = calendar.month_name[selected_months_numbers[i]]
                    target_key = f'{month_name.lower()}_target'
                    achieve_key = f'{month_name.lower()}_achieve'
                    percent_key = f'{month_name.lower()}_percentage'
                    month_records[target_key] = 0
                    month_records[achieve_key] = 0
                    month_records[percent_key] = 0
                line_data = {
                    'sl_no': sl_no,
                    'zone': zone_name,
                    'region': region_name,
                    'roadmap': roadmap,
                    'asc_name': asc_name,
                    'asm_name': sales_target.asm_id.name,
                    'aisp_no': 'N/A',
                    'remarks': self.remarks or '',
                    'target_data': [],
                }
                for month_int in selected_months_numbers:
                    month_name = calendar.month_name[int(month_int)].lower()
                    len_of_weeks[month_name] = 0
                    week_names = ['week1', 'week2', 'week3', 'week4', 'week5']
                    default_week_data_list = [
                        {f"{week}_target": 0.0, f"{week}_achieve": 0.0,
                         f"{week}_percentage": 0.0}
                        for week in week_names
                    ]
                    default_week_data = {}
                    for week in week_names:
                        default_week_data[f"{week}_target"] = 0
                        default_week_data[f"{week}_achieve"] = 0.0
                        default_week_data[f"{week}_percentage"] = 0.0

                    line_data[month_name] = {
                        'week_names': week_names,
                        'week_data_list': default_week_data_list,
                        'week_data': default_week_data
                    }
                for line in sales_target.product_sales_target_line_ids:
                    month_name = calendar.month_name[int(line.month)].lower()
                    if int(line.month) in selected_months_numbers:
                        if self.asc_type == 'weekly':
                            for w in week_names:
                                target_achieved = self.get_sales_achieved(product_id=line.product_id.id,
                                                                          month=line.month, asc_id=sales_target.asc_id,
                                                                          week=w)

                                week_data = {f"{w}_target": line.weekly_target_quantity,
                                             f"{w}_achieve": target_achieved,
                                             f"{w}_percentage": target_achieved / line.weekly_target_quantity * 100,
                                             }
                                line_data[month_name]['week_data_list'].append(week_data)
                                new_data = {}
                                for data in line_data[month_name]['week_data_list']:
                                    for key, value in data.items():
                                        if key in new_data:
                                            new_data[key] += value
                                        else:
                                            new_data[key] = value
                                line_data[month_name]['week_data'] = new_data
                            # if line.weekly_target_lines:
                            #     len_of_weeks[month_name] = len(line.weekly_target_lines)
                            #     for weekly in line.weekly_target_lines:
                            #         if weekly.name not in line_data[month_name]['week_names']:
                            #             line_data[month_name]['week_names'].append(weekly.name)
                            #         week_data = {f"{weekly.name}_target": weekly.target,
                            #                      f"{weekly.name}_achieve": weekly.achieve,
                            #                      f"{weekly.name}_percentage": weekly.completion_percentage,
                            #                      }
                            #         line_data[month_name]['week_data_list'].append(week_data)
                            #     new_data = {}
                            #     for data in line_data[month_name]['week_data_list']:
                            #         for key, value in data.items():
                            #             if key in new_data:
                            #                 new_data[key] += value
                            #             else:
                            #                 new_data[key] = value
                            #     line_data[month_name]['week_data'] = new_data
                        else:
                            target_key = f'{month_name.lower()}_target'
                            achieve_key = f'{month_name.lower()}_achieve'
                            percent_key = f'{month_name.lower()}_percentage'
                            # if not line_data.get('target_key'):
                            if target_key not in line_data:
                                line_data[target_key] = 0

                            # if not line_data.get('achieve_key'):
                            if achieve_key not in line_data:
                                line_data[achieve_key] = 0
                            # if not line_data.get('percent_key'):
                            if percent_key not in line_data:
                                line_data[percent_key] = 0
                            target_value = line.target_value
                            achieved_value = line.target_achieved
                            line_data[target_key] += target_value
                            line_data[achieve_key] += achieved_value
                            line_data[percent_key] = (line_data[achieve_key] / line_data[
                                target_key]) * 100 if target_value else 0
                            # if not line_data.get('total_target'):
                            if not line_data.get('total_target'):
                                line_data['total_target'] = 0
                            if not line_data.get('total_achieve'):
                                line_data['total_achieve'] = 0
                            line_data['total_target'] += target_value
                            line_data['total_achieve'] += achieved_value

                            line_data['cumulative_percentage'] = (line_data['total_achieve'] / line_data[
                                'total_target']) * 100 if line_data['total_target'] else 0
                for key, value in month_records.items():
                    if key not in line_data:
                        line_data[key] = value
                asc_data[zone_name][region_name].append(line_data)
                sl_no += 1  # Increment serial number for each line
            # Convert the grouped data into a sorted list format

            for zone_name in sorted(asc_data.keys()):
                for region_name in sorted(asc_data[zone_name].keys()):
                    for line in asc_data[zone_name][region_name]:
                        results.append(line)

        elif self.report_type == 'product':
            product_data = {}
            sl_no = 1

            for sales_target in sales_target_model.search(domain):
                asc_name = sales_target.asc_id.name
                roadmap = sales_target.asc_id.roadmap_id
                zone_name = sales_target.asc_id.zone_id.name if sales_target.asc_id.zone_id else 'No Zone'
                region_name = sales_target.asc_id.region_id.name if sales_target.asc_id.region_id else 'No Region'

                if zone_name not in product_data:
                    product_data[zone_name] = {}

                if region_name not in product_data[zone_name]:
                    product_data[zone_name][region_name] = {}
                # month_records = {}

                for line in sales_target.product_sales_target_line_ids:
                    product_name = line.product_id.name
                    if product_name not in product_data[zone_name][region_name]:
                        # Initialize the product data structure
                        # if asc_name in product_data[zone_name][region_name].get('asc_name'):
                        #     continue

                        product_data[zone_name][region_name][product_name] = {
                            'sl_no': sl_no,
                            'zone': zone_name,
                            'region': region_name,
                            'asc_name': asc_name,
                            'product': product_name,
                            'remarks': self.remarks or '',
                            'total_target': 0,
                            'total_achieve': 0,
                            'cumulative_percentage': 0,
                        }
                        # Initialize monthly data
                        for i in range(len(selected_months_numbers)):
                            month_name = calendar.month_name[selected_months_numbers[i]].lower()
                            product_data[zone_name][region_name][product_name][f'{month_name}_target'] = 0
                            product_data[zone_name][region_name][product_name][f'{month_name}_achieve'] = 0
                            product_data[zone_name][region_name][product_name][f'{month_name}_percentage'] = 0
                    product_data[zone_name][region_name][product_name]['total_target'] = 0
                    product_data[zone_name][region_name][product_name]['total_achieve'] = 0
                    product_data[zone_name][region_name][product_name]['cumulative_percentage'] =0
                    # Populate the product data with sales target and achievement
                    month_name = calendar.month_name[int(line.month)].lower()
                    if int(line.month) in selected_months_numbers:
                        if self.asc_type == 'monthly':
                            target_value = line.target_value
                            achieved_value = line.target_achieved

                            product_data[zone_name][region_name][product_name][f'{month_name}_target'] = target_value
                            product_data[zone_name][region_name][product_name][
                                f'{month_name}_achieve'] = achieved_value
                            product_data[zone_name][region_name][product_name][f'{month_name}_percentage'] = (
                                achieved_value / target_value * 100 if target_value else 0
                            )
                            product_data[zone_name][region_name][product_name]['total_target'] += target_value
                            product_data[zone_name][region_name][product_name]['total_achieve'] += achieved_value
                            product_data[zone_name][region_name][product_name]['cumulative_percentage'] = (
                                product_data[zone_name][region_name][product_name]['total_achieve']
                                / product_data[zone_name][region_name][product_name]['total_target'] * 100
                                if product_data[zone_name][region_name][product_name]['total_target']
                                else 0
                            )
                            # Update totals


                        else:
                            raise ValidationError(
                                f"Product wise weekly sales targets vs achievements are not created for the following: {self.asc_type}")

            sl_no += 1  # Increment serial number for each product

            # Convert the grouped data into a sorted list format
            for zone_name in sorted(product_data.keys()):
                for region_name in sorted(product_data[zone_name].keys()):
                    for product_name, product_info in product_data[zone_name][region_name].items():
                        results.append(product_info)

        # Pass selected months as part of the data for dynamic headers
        return {
            'doc_ids': self.env.context.get('active_ids'),
            'doc_model': 'brac.sales.target',
            'data': {
                'data_lines': results,
                'selected_months': [calendar.month_name[int(i)].lower() for i in
                                    selected_months_numbers] if self.is_details else [],
                'len_of_weeks': len_of_weeks if len_of_weeks else [],
            },
            'docs': self.env['brac.sales.target'].browse(self.env.context.get('active_ids')),
        }

    def preview_pdf_taget_achieve(self, report_type: str = "qweb-html"):
        if self.report_type == 'aisp' and self.asc_type == 'weekly':
            # breakpoint()
            report = self.env.ref("sales_target.action_report_aisp_brac_weekly_target_achievement_wizard")
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

        elif self.report_type == 'aisp' and self.asc_type != 'weekly':
            report = self.env.ref("sales_target.action_report_brac_target_achievement_wizard")
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

        elif self.report_type == 'product' and self.asc_type != 'weekly':
            report = self.env.ref("sales_target.action_product_report_brac_target_achievement_wizard")
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

        elif self.report_type == 'asc' and self.asc_type != 'weekly':
            report = self.env.ref("sales_target.action_report_asc_asm_brac_target_achievement_wizard")
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

        elif self.report_type == 'asc' and self.asc_type == 'weekly':
            # breakpoint()
            report = self.env.ref("sales_target.action_report_asc_asm_brac_weekly_target_achievement_wizard")
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

    def print_pdf_taget_achieve(self):
        if self.report_type == 'aisp' and self.asc_type != 'weekly':
            report = self.env.ref("sales_target.action_report_brac_target_achievement_wizard")
            report.sudo().write({"report_type": "qweb-pdf"})

            data = self.action_fetch_data()
            # return report.report_action(self, data=data)
            return report.report_action(self)

        elif self.report_type == 'asc' and self.asc_type != 'weekly':
            report = self.env.ref("sales_target.action_report_asc_asm_brac_target_achievement_wizard")
            report.sudo().write({"report_type": "qweb-pdf"})

            data = self.action_fetch_data()
            # return report.report_action(self, data=data)
            return report.report_action(self)

        elif self.report_type == 'asc' and self.asc_type == 'weekly':
            report = self.env.ref("sales_target.action_report_asc_asm_brac_weekly_target_achievement_wizard")
            report.sudo().write({"report_type": "qweb-pdf"})

            data = self.action_fetch_data()
            # return report.report_action(self, data=data)
            return report.report_action(self)

        elif self.report_type == 'product' and self.asc_type == 'monthly':
            report = self.env.ref("sales_target.action_product_report_brac_target_achievement_wizard")
            report.sudo().write({"report_type": "qweb-pdf"})

            # data = self.action_fetch_data()
            # return report.report_action(self, data=data)
            return report.report_action(self)

        elif self.report_type == 'aisp' and self.asc_type == 'weekly':
            report = self.env.ref("sales_target.action_report_aisp_brac_weekly_target_achievement_wizard")
            report.sudo().write({"report_type": "qweb-pdf"})

            data = self.action_fetch_data()
            # return report.report_action(self, data=data)
            return report.report_action(self)

    def print_excel_taget_achieve(self):
        if self.report_type == 'aisp' and self.asc_type == 'monthly':
            report = self.env.ref("sales_target.aisp_target_achieve_report_xl_action")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action

        elif self.report_type == 'asc' and self.asc_type == 'monthly':
            report = self.env.ref("sales_target.asc_target_achieve_report_xl_action")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action

        # asc-weekly: implemented but all are : 0(hence commented: need to develop in main wizard py-file)
        elif self.report_type == 'asc' and self.asc_type == 'weekly':
            report = self.env.ref("sales_target.asc_weekly_target_achieve_report_xl_action")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action

        elif self.report_type == 'product' and self.asc_type == 'monthly':
            report = self.env.ref("sales_target.asc_product_target_achieve_report_excel_action")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action

        # aisp-weekly: not implemented (hence commented)
        # elif self.report_type == 'aisp' and self.asc_type == 'weekly':
        #     report = self.env.ref("sales_target.action_report_aisp_brac_weekly_target_achievereport_xl_action")
        #     data = self.action_fetch_data()
        #     action = report.report_action(self, data)
        #     action.update({'close_on_report_download': True})
        #     return action
