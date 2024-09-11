from odoo import models, fields, api
import calendar


class CustomMonthSelection(models.Model):
    _name = 'custom.month.selection'
    _description = """Get selection of all months."""
    name = fields.Char(string='Month')
    month = fields.Selection(lambda self: self._get_month_selection())

    @api.model
    def _get_month_selection(self):
        """Get selection of all months."""
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]


class SalesTargetWizard(models.TransientModel):
    _name = 'sales.target.wizard'
    _description = 'Sales Target Report Wizard'

    month_selection = fields.Many2many('custom.month.selection', string='Month', required=True)
    remarks = fields.Char(string="Remarks")
    report_type = fields.Selection(
        [('aisp', 'AISP Report'), ('asc', 'ASC Report')],
        string="Report Type",
        required=True,
        help="Select the type of report to generate"
    )
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)

    @api.model
    def _get_month_selection(self):
        """Get selection of all months."""
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]

    def action_fetch_data(self):
        """Fetch data dynamically for the selected months and report type."""
        sales_target_model = self.env['brac.sales.target']
        selected_months = self.month_selection
        results = []

        if self.report_type == 'aisp':
            # Fetch data for AISP-wise report and group by region
            region_data = {}
            sl_no = 1  # Initialize serial number
            for sales_target in sales_target_model.search([]):
                for line in sales_target.aisp_sales_target_line_ids:
                    region_name = line.asc_id.region_id.name if line.asc_id.region_id else 'No Region'

                    if region_name not in region_data:
                        region_data[region_name] = []

                    line_data = {
                        'sl_no': sl_no,
                        'asc_name': line.asc_id.name,
                        'region_name': region_name,
                        'aisp_name': line.aisp_id.name,
                        'aisp_id': line.aisp_id.id,
                        'target_data': [],
                        'total_target': 0,
                        'total_achieve': 0,
                        'remarks': self.remarks or ''
                    }

                    for month in selected_months:
                        if int(line.month) == int(month.month):  # Match month selection to line month
                            # Fetch the dynamic data for the selected month
                            target_value = line.target_value
                            achieved_value = line.target_achieved
                            target_key = f'{month.name}_target'
                            achieve_key = f'{month.name}_achieve'
                            line_data[target_key] = target_value
                            line_data[achieve_key] = achieved_value
                            # Append the data for the selected month to the line data
                            # line_data['target_data'].append({
                            #     'month': month.name,
                            #     'target': target_value,
                            #     'achieved': achieved_value
                            # })

                            # Update totals
                            line_data['total_target'] += target_value
                            line_data['total_achieve'] += achieved_value

                    region_data[region_name].append(line_data)
                    sl_no += 1  # Increment serial number for each line

            # Convert region data to a sorted list format for rendering
            for region_name in sorted(region_data.keys()):
                for line in region_data[region_name]:
                    results.append(line)

        elif self.report_type == 'asc':
            # Fetch data for ASC-wise report
            for sales_target in sales_target_model.search([]):
                asc_data = {}
                for line in sales_target.aisp_sales_target_line_ids:
                    asc_id = line.asc_id.id
                    if asc_id not in asc_data:
                        asc_data[asc_id] = {
                            'asc_name': line.asc_id.name,
                            'asm_name': line.sales_target_id.asm_id.name,
                            'region_name': line.asc_id.region_id.name if line.asc_id.region_id else 'No Region',
                            'target_data': [],
                            'total_target': 0,
                            'total_achieve': 0,
                            'remarks': self.remarks or ''
                        }

                    for month in selected_months:
                        if int(line.month) == int(month.month):  # Match month selection to line month
                            # Fetch the dynamic data for the selected month
                            target_value = line.target_value
                            achieved_value = line.target_achieved

                            # Update target data for ASC
                            asc_data[asc_id]['target_data'].append({
                                'month': month.name,
                                'target': target_value,
                                'achieved': achieved_value
                            })

                            # Update totals for ASC
                            asc_data[asc_id]['total_target'] += target_value
                            asc_data[asc_id]['total_achieve'] += achieved_value

                # Convert the ASC data to a list format for rendering
                for asc_id, data in asc_data.items():
                    data['cumulative_percentage'] = (data['total_achieve'] / data['total_target']) * 100 if data[
                        'total_target'] else 0
                    results.append(data)

        # Pass selected months as part of the data for dynamic headers
        return {
            'doc_ids': self.env.context.get('active_ids'),
            'doc_model': 'brac.sales.target',
            'data': {
                'data_lines': results,
                'selected_months': [month.name for month in selected_months],
            },
            'docs': self.env['brac.sales.target'].browse(self.env.context.get('active_ids')),
        }

    def preview_pdf_taget_achieve(self, report_type: str = "qweb-html"):
        report = self.env.ref("sales_target.action_report_brac_target_achievement_wizard")
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_pdf_taget_achieve(self):
        report = self.env.ref("sales_target.action_report_brac_target_achievement_wizard")
        report.sudo().write({"report_type": "qweb-pdf"})

        data = self.action_fetch_data()
        return report.report_action(self, data=data)