from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
import calendar


class BudgetReportWizard(models.TransientModel):
    _name = 'production.budget.report.wizard'
    _description = 'Production Budget Report Wizard'

    fiscal_year_id = fields.Many2one('account.fiscal.year', string='Fiscal Year', required=True)
    bull_station_ids = fields.Many2many('bull.station', string='Bull Station')
    month_ids = fields.Many2many(
        'budget.month.selection',
        string='Select Months',
        help='Select the months for which you want to generate the report.'
    )

    def action_fetch_data(self):
        # Ensure at least one month is selected
        if not self.month_ids:
            raise UserError("You must select at least one month to generate the report.")

        # Generate a dictionary to hold report data
        report_data = {}

        # Get production budget lines based on fiscal year and bull station
        domain = [
            ('production_budget_id.fiscal_year', '=', self.fiscal_year_id.id)
        ]
        if self.bull_station_ids:
            domain.append(('production_budget_id.bull_station_id', 'in', self.bull_station_ids.ids))
        if self.month_ids:
            domain.append(('month', 'in', self.month_ids.mapped('month_number')))

        budget_lines = self.env['brac.production.budget.line'].search(domain)

        # Check if any budget lines were found
        if not budget_lines:
            raise ValidationError("No budget lines found for the selected criteria.")

        for line in budget_lines:
            bull_station = line.production_budget_id.bull_station_id.name
            product = line.product_id.name
            if bull_station not in report_data:
                report_data[bull_station] = {}
                if product not in report_data[bull_station]:
                    report_data[bull_station][product] = {}
                    for month in self.month_ids:
                        report_data[bull_station][product]['bull_station'] = bull_station
                        report_data[bull_station][product][
                            f"{calendar.month_name[int(month.month_number)]}_planned"] = 0
                        report_data[bull_station][product][
                            f"{calendar.month_name[int(month.month_number)]}_practical"] = 0
                        report_data[bull_station][product][
                            f"{calendar.month_name[int(month.month_number)]}_difference"] = 0
                        report_data[bull_station][product][
                            f"{calendar.month_name[int(month.month_number)]}_variance"] = 0

                report_data[bull_station][product][
                    f"{calendar.month_name[int(line.month)]}_planned"] += line.planned_amount
                report_data[bull_station][product][
                    f"{calendar.month_name[int(line.month)]}_practical"] += line.practical_amount
                report_data[bull_station][product][
                    f"{calendar.month_name[int(line.month)]}_difference"] += line.difference
                report_data[bull_station][product][
                    f"{calendar.month_name[int(line.month)]}_variance"] += line.achieve_percentage
        return {
            'default_report_data': report_data,
            'default_month_names': [calendar.month_name[int(month.month_number)] for month in self.month_ids],

        }

    def print_excel_budget_report(self):
        report = self.env.ref("brac_production.action_xl_production_budget_report")
        data = self.action_fetch_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action

        # final_report_data = []
        # for line in report_data:
        #     for month in report_data[line]:
        #         final_report_data.append({
        #             'product': line,
        #             'month': calendar.month_name[month],
        #             'planned_amount': report_data[line][month]['planned_amount'],
        #             'practical_amount': report_data[line][month]['practical_amount'],
        #             'difference': report_data[line][month]['difference'],
        #         })
        # Return the report data to the context or a new action (optional)


class BudgetMonthSelection(models.Model):
    _name = 'budget.month.selection'
    _description = 'Budget Month Selection'

    name = fields.Char(string='Month Name', required=True)
    month_number = fields.Selection(
        [(str(i), calendar.month_name[i]) for i in range(1, 13)],
        string='Month Number',
        required=True
    )
