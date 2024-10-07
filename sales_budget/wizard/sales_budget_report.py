from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
import calendar


class BudgetReportWizard(models.TransientModel):
    _name = 'sales.budget.report.wizard'
    _description = 'Sales Budget Report Wizard'

    fiscal_year_id = fields.Many2one('account.fiscal.year', string='Fiscal Year', required=True)
    bull_station_ids = fields.Many2many('bull.station', string='Bull Station')
    month_ids = fields.Many2many(
        'sales.budget.month.selection',
        string='Select Months',
        help='Select the months for which you want to generate the report.'
    )

    def action_fetch_data(self):
        # Ensure at least one month is selected
        if not self.month_ids:
            raise UserError("You must select at least one month to generate the report.")

        # Generate a dictionary to hold report data
        report_data = {}

        # Get sales budget lines based on fiscal year and bull station
        domain = [
            ('sale_budget_id.fiscal_id', '=', self.fiscal_year_id.id)
        ]
        if self.bull_station_ids:
            domain.append(('warehouse_id', 'in', self.bull_station_ids.warehouse_id.ids))
        if self.month_ids:
            domain.append(('month', 'in', self.month_ids.mapped('month_number')))

        budget_lines = self.env['sale.budget.line'].search(domain)

        # Check if any budget lines were found
        if not budget_lines:
            raise ValidationError("No budget lines found for the selected criteria.")

        for line in budget_lines:
            warehouse = line.warehouse_id.name
            product = line.product_id.name
            if warehouse not in report_data:
                report_data[warehouse] = {}
                if product not in report_data[warehouse]:
                    report_data[warehouse][product] = {}
                    for month in self.month_ids:
                        report_data[warehouse][product][f"{calendar.month_name[int(month.month_number)]}_unit"] = 0
                        report_data[warehouse][product][
                            f"{calendar.month_name[int(month.month_number)]}_budget_unit"] = 0
                        report_data[warehouse][product][
                            f"{calendar.month_name[int(month.month_number)]}_actual_unit"] = 0
                        report_data[warehouse][product][
                            f"{calendar.month_name[int(month.month_number)]}_variance_unit"] = 0
                        report_data[warehouse][product][
                            f"{calendar.month_name[int(month.month_number)]}_percentage_unit"] = 0

                        report_data[warehouse][product][
                            f"{calendar.month_name[int(month.month_number)]}_budget_amount"] = 0
                        report_data[warehouse][product][
                            f"{calendar.month_name[int(month.month_number)]}_actual_amount"] = 0
                        report_data[warehouse][product][
                            f"{calendar.month_name[int(month.month_number)]}_variance_amount"] = 0
                        report_data[warehouse][product][
                            f"{calendar.month_name[int(month.month_number)]}_percentage_amount"] = 0

                report_data[warehouse][product][f"{calendar.month_name[int(line.month)]}_unit"] += line.unit
                report_data[warehouse][product][f"{calendar.month_name[int(line.month)]}_budget_unit"] += line.budget
                report_data[warehouse][product][f"{calendar.month_name[int(line.month)]}_actual_unit"] += line.actual
                report_data[warehouse][product][
                    f"{calendar.month_name[int(line.month)]}_variance_unit"] += line.budget - line.actual
                report_data[warehouse][product][
                    f"{calendar.month_name[int(month.month_number)]}_percentage_unit"] = line.actual / line.budget * 100 if line.budget > 0 else 0
                report_data[warehouse][product][
                    f"{calendar.month_name[int(line.month)]}_budget_amount"] += line.budget * line.unit
                report_data[warehouse][product][
                    f"{calendar.month_name[int(line.month)]}_actual_amount"] += line.actual * line.unit
                report_data[warehouse][product][
                    f"{calendar.month_name[int(line.month)]}_variance_amount"] += (
                                                                                              line.budget - line.actual) * line.unit
                report_data[warehouse][product][
                    f"{calendar.month_name[int(month.month_number)]}_percentage_amount"] = line.actual / line.budget * 100 if line.budget > 0 else 0

        return {
            'default_report_data': report_data,
            'default_month_names': [calendar.month_name[int(month.month_number)] for month in self.month_ids],
        }

    def print_excel_budget_report(self):
        report = self.env.ref("brac_sales.action_xl_sales_budget_report")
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


class SalesBudgetMonthSelection(models.Model):
    _name = 'sales.budget.month.selection'
    _description = 'Sales Budget Month Selection'

    name = fields.Char(string='Month Name', required=True)
    month_number = fields.Selection(
        [(str(i), calendar.month_name[i]) for i in range(1, 13)],
        string='Month Number',
        required=True
    )
