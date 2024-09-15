from odoo import models, fields, api
import calendar


class CustomMonthSelection(models.Model):
    _name = 'custom.month.selection'
    _description = """Get selection of all months."""
    _sql_constraints = [
        ('unique_month', 'UNIQUE(name, month)',
         'A product can only have one target per month in a specific sales target.')
    ]
    name = fields.Char(string='Name')
    month = fields.Selection(lambda self: self._get_month_selection())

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
        [('aisp', 'AISP Report'), ('asc', 'ASC Report')],
        string="Report Type",
        required=True,
        help="Select the type of report to generate"
    )
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    is_details = fields.Boolean(string="Show Details", default=True)

    @api.model
    def _get_month_selection(self):
        """Get selection of all months."""
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]

    def action_fetch_data(self):
        """Fetch data dynamically for the selected months and report type."""
        sales_target_model = self.env['brac.sales.target']
        if self.fiscal_year and not self.month_selection:
            months_in_fiscal_year = []
            month_record = self.env['custom.month.selection'].search([])
            if month_record:
                months_in_fiscal_year.extend(month_record.ids)
            self.month_selection = [(6, 0, months_in_fiscal_year)]

        selected_months = self.month_selection
        results = []
        selected_months_numbers = [int(month.month) for month in selected_months]
        # Define search domain based on the selected filters
        domain = []
        if self.fiscal_year:
            domain.append(('fiscal_year', '=', self.fiscal_year.id))  # Add fiscal year to domain
        if self.zone_ids:
            domain.append(('zone_id', 'in', self.zone_ids.ids))
        if self.region_ids:
            domain.append(('region_id', 'in', self.region_ids.ids))
        if self.asc_ids:
            domain.append(('asc_id', 'in', self.asc_ids.ids))

        if self.report_type == 'aisp':
            # Fetch data for AISP-wise report and group by Zone, Region, and ASC
            aisp_data = {}
            sl_no = 1  # Initialize serial number
            for sales_target in sales_target_model.search(domain):
                for line in sales_target.aisp_sales_target_line_ids:
                    zone_name = line.asc_id.zone_id.name if line.asc_id.zone_id else 'No Zone'
                    region_name = line.asc_id.region_id.name if line.asc_id.region_id else 'No Region'
                    asc_name = line.asc_id.name

                    if zone_name not in aisp_data:
                        aisp_data[zone_name] = {}

                    if region_name not in aisp_data[zone_name]:
                        aisp_data[zone_name][region_name] = []

                    line_data = {
                        'sl_no': sl_no,  # Serial number for each line
                        'zone': zone_name,
                        'region': region_name,
                        'asc_name': asc_name,
                        'aisp_name': line.aisp_id.name,
                        'aisp_id': line.aisp_id.id,
                        'target_data': [],
                        'total_target': 0,
                        'total_achieve': 0,
                        'remarks': self.remarks or ''
                    }
                    for month in selected_months:
                        target_key = f'{month.name.lower()}_target'
                        achieve_key = f'{month.name.lower()}_achieve'
                        if int(line.month) == int(month.month):
                            target_value = line.target_value
                            achieved_value = line.target_achieved
                            line_data[target_key] = target_value
                            line_data[achieve_key] = achieved_value
                            line_data['total_target'] += target_value
                            line_data['total_achieve'] += achieved_value
                        else:
                            line_data[target_key] = 0
                            line_data[achieve_key] = 0

                    aisp_data[zone_name][region_name].append(line_data)
                    sl_no += 1  # Increment serial number for each line

            # Convert the grouped data into a sorted list format
            for zone_name in sorted(aisp_data.keys()):
                for region_name in sorted(aisp_data[zone_name].keys()):
                    for line in aisp_data[zone_name][region_name]:
                        results.append(line)

        elif self.report_type == 'asc':
            # Fetch data for ASC-wise report and group by Zone, Region, and ASC
            asc_data = {}
            sl_no = 1  # Initialize serial number
            for sales_target in sales_target_model.search(domain):

                asc_name = sales_target.asc_id.name
                zone_name = sales_target.asc_id.zone_id.name if sales_target.asc_id.zone_id else 'No Zone'
                region_name = sales_target.asc_id.region_id.name if sales_target.asc_id.region_id else 'No Region'

                if zone_name not in asc_data:
                    asc_data[zone_name] = {}

                if region_name not in asc_data[zone_name]:
                    asc_data[zone_name][region_name] = []


                line_data = {
                    'sl_no': sl_no,
                    'zone': zone_name,
                    'region': region_name,
                    'asc_name': asc_name,
                    'asm_name': sales_target.asm_id.name,
                    'aisp_no': sales_target.asc_id.number_of_AISP,

                    'cumulative_percentage': 0,  # Initialize cumulative percentage
                    'remarks': self.remarks or '',
                    'target_data': [],
                    'total_target': 0,
                    'total_achieve': 0
                }
                for month_num in selected_months_numbers:
                    month_name = calendar.month_name[month_num]
                    target_key = f'{month_name.lower()}_target'
                    achieve_key = f'{month_name.lower()}_achieve'
                    percent_key = f'{month_name.lower()}_percentage'

                    # Set default values for the month
                    line_data[target_key] = 0
                    line_data[achieve_key] = 0
                    line_data[percent_key] = 0
                for line in sales_target.product_sales_target_line_ids:

                    if int(line.month) in selected_months_numbers:
                        month_name = calendar.month_name[int(line.month)]
                        target_key = f'{month_name.lower()}_target'
                        achieve_key = f'{month_name.lower()}_achieve'
                        percent_key = f'{month_name.lower()}_percentage'
                        target_value = line.target_value
                        achieved_value = line.target_achieved
                        line_data[target_key] += target_value
                        line_data[achieve_key] += achieved_value
                        line_data[percent_key] = (achieved_value / target_value) * 100 if target_value else 0
                        line_data['total_target'] += target_value
                        line_data['total_achieve'] += achieved_value

                    line_data['cumulative_percentage'] = (line_data['total_achieve'] / line_data[
                        'total_target']) * 100 if line_data['total_target'] else 0
                asc_data[zone_name][region_name].append(line_data)
                sl_no += 1  # Increment serial number for each line
            # Convert the grouped data into a sorted list format
            for zone_name in sorted(asc_data.keys()):
                for region_name in sorted(asc_data[zone_name].keys()):
                    for line in asc_data[zone_name][region_name]:
                        results.append(line)

        # Pass selected months as part of the data for dynamic headers
        return {
            'doc_ids': self.env.context.get('active_ids'),
            'doc_model': 'brac.sales.target',
            'data': {
                'data_lines': results,
                'selected_months': [month.name for month in selected_months] if self.is_details else [],
            },
            'docs': self.env['brac.sales.target'].browse(self.env.context.get('active_ids')),
        }

    def preview_pdf_taget_achieve(self, report_type: str = "qweb-html"):
        if self.report_type == 'aisp':
            report = self.env.ref("sales_target.action_report_brac_target_achievement_wizard")
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

        elif self.report_type == 'asc':
            report = self.env.ref("sales_target.action_report_asc_asm_brac_target_achievement_wizard")
            report.sudo().write({"report_type": report_type})
            return report.report_action(self)

    def print_pdf_taget_achieve(self):
        if self.report_type == 'aisp':
            report = self.env.ref("sales_target.action_report_brac_target_achievement_wizard")
            report.sudo().write({"report_type": "qweb-pdf"})

            data = self.action_fetch_data()
            return report.report_action(self, data=data)

        elif self.report_type == 'asc':
            report = self.env.ref("sales_target.action_report_asc_asm_brac_target_achievement_wizard")
            report.sudo().write({"report_type": "qweb-pdf"})

            data = self.action_fetch_data()
            return report.report_action(self, data=data)
