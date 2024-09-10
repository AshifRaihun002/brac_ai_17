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

    # Define the month selection field to allow multiple selection
    # month_selection = fields.Selection(
    #     selection=lambda self: self._get_month_selection(),
    #     string='Month',
    #     required=True,
    #     help="Select a month for which the target is set."
    # )
    month_selection = fields.Many2many('custom.month.selection', string='Month')
    remarks = fields.Char(string="Remarks")

    @api.model
    def _get_month_selection(self):
        """Get selection of all months."""
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]

    def action_fetch_data(self):
        """Fetch data dynamically for the selected months."""
        sales_target_model = self.env['brac.sales.target']
        selected_months = self.month_selection

        results = []

        for sales_target in sales_target_model.search([]):
            for line in sales_target.aisp_sales_target_line_ids:
                line_data = {
                    'asc_name': line.asc_id.name,
                    'region_name': line.asc_id.region_id.name if line.asc_id.region_id else '',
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

                        # Append the data for the selected month to the line data
                        line_data['target_data'].append({
                            'month': month.name,
                            'target': target_value,
                            'achieved': achieved_value
                        })

                        # Update totals
                        line_data['total_target'] += target_value
                        line_data['total_achieve'] += achieved_value

                results.append(line_data)

        # Return results or perform any further action
        return results
