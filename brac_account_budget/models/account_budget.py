# -*- coding: utf-8 -*-
import base64
import io
from odoo import models, fields, api,_
from odoo.exceptions import ValidationError
import xlsxwriter
from datetime import datetime,timedelta
import calendar

MONTH_DICT = {
    "01": "January", "02": "February", "03": "March",
    "04": "April", "05": "May", "06": "June", "07": "July",
    "08": "August", "09": "September", "10": "October", "11": "November", "12": "December"
}


class BracAccountBudgetHead(models.Model):
    _name = 'crossovered.budget.account.head'
    _description = 'Budget Account Head'

    name= fields.Char(string='Name')
    code = fields.Char(string='Code')

class bracAccountBudget(models.Model):
    _inherit = 'crossovered.budget'

    bullstation_id =fields.Many2one('stock.warehouse')



    def _format_xls(self,data, worksheet,workbook):
        bold_format = workbook.add_format({'bold': True, 'text_wrap': True})
        center_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True
        })
        header_format = workbook.add_format({'bold': True, 'bg_color': '#FFC000', 'align': 'center', 'text_wrap': True,'border': 1, 'border_color': 'black'})
        grand_total_header_format = workbook.add_format(
            {'bold': True, 'bg_color': '#FCD5B4', 'align': 'center', 'valign': 'vcenter', 'text_wrap': True, 'border': 1, 'border_color': 'black'})
        grand_grand_total_header_format = workbook.add_format(
            {'bold': True, 'bg_color': 'green', 'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
             'border': 1, 'border_color': 'black'})
        currency_format = workbook.add_format({'num_format': '#,##0.00', 'align': 'right'})

        budget = data['budget']
        month_data = data['month']

        # Adding headers remains the same
        worksheet.write(0, 0, 'Particulars', header_format)
        col = 1

        for month in month_data:
            split_month_year = month.split('_')
            worksheet.merge_range(0, col, 0, col + 5, f"{MONTH_DICT.get(split_month_year[0])}-{split_month_year[1]}",
                                  grand_total_header_format)
            col += 6

        row = 0
        worksheet.merge_range(row, col, row, col + 5, 'Grand Total', grand_total_header_format)
        worksheet.write(row + 1, col, 'Budget', header_format)
        worksheet.write(row + 1, col + 1, '%', header_format)
        worksheet.write(row + 1, col + 2, 'Actual', header_format)
        worksheet.write(row + 1, col + 3, '%', header_format)
        worksheet.write(row + 1, col + 4, 'Difference', header_format)
        worksheet.write(row + 1, col + 5, 'Variance-%', header_format)

        # Add sub-headers for each month
        col = 1
        for _ in month_data:
            worksheet.write(row + 1, col, 'Budget', header_format)
            worksheet.write(row + 1, col + 1, '%', header_format)
            worksheet.write(row + 1, col + 2, 'Actual', header_format)
            worksheet.write(row + 1, col + 3, '%', header_format)
            worksheet.write(row + 1, col + 4, 'Difference', header_format)
            worksheet.write(row + 1, col + 5, 'Variance-%', header_format)
            col += 6

        # Write data rows
        row += 2
        # Initialize total variables
        grand_grand_total_budget = [0] * len(month_data)
        grand_grand_total_actual = [0] * len(month_data)
        grand_grand_total_difference = [0] * len(month_data)
        grand_grand_total_var_percent = [0] * len(month_data)

        total_initial = 0
        for head, coa_data in budget.items():
            month_wise_totals = {month: {'planned': 0, 'practical': 0, 'difference': 0, 'var_percent': 0} for month in
                                 month_data}
            worksheet.merge_range(row, 0, row, 6, head, bold_format)
            row += 1

            row_last_grand_total_planned = 0
            row_last_grand_total_practical = 0
            row_last_grand_total_difference = 0
            row_last_grand_total_var_percent = 0

            for coa, months in coa_data.items():
                worksheet.write(row, 0, coa, center_format)

                grand_total_planned = 0
                grand_total_practical = 0
                grand_total_difference = 0
                grand_total_var_percent = 0

                col = 1
                for  month_index, month in enumerate(month_data):
                    month_num = month.split('_')[0]
                    if month_num in months:
                        planned_amount = months[month_num].get('planned_amount', 0)
                        practical_amount = months[month_num].get('practical_amount', 0)
                        percentage = months[month_num].get('percentage', 0)
                        difference = planned_amount - practical_amount
                        var_percent = (difference / planned_amount) * 100 if planned_amount > 0 else 0

                        worksheet.write(row, col, planned_amount, currency_format)
                        worksheet.write(row, col + 2, practical_amount, currency_format)
                        worksheet.write(row, col + 3, percentage, currency_format)
                        worksheet.write(row, col + 4, difference, currency_format)
                        worksheet.write(row, col + 5, var_percent, currency_format)

                        # Accumulate month-wise totals
                        month_wise_totals[month]['planned'] += planned_amount
                        month_wise_totals[month]['practical'] += practical_amount
                        month_wise_totals[month]['difference'] += difference
                        month_wise_totals[month]['var_percent'] += var_percent

                        grand_total_planned += planned_amount
                        grand_total_practical += practical_amount
                        grand_total_difference += difference
                        grand_total_var_percent += var_percent

                        # Update grand totals for each month
                        grand_grand_total_budget[month_index] += grand_total_planned
                        grand_grand_total_actual[month_index] += grand_total_practical
                        grand_grand_total_difference[month_index] += grand_total_difference
                        grand_grand_total_var_percent[month_index] += grand_total_var_percent

                        row_last_grand_total_planned += grand_total_planned
                        row_last_grand_total_practical += grand_total_practical
                        row_last_grand_total_difference += grand_total_difference
                        row_last_grand_total_var_percent += grand_total_var_percent

                    col += 6

                # Write the row-wise grand total after the months
                worksheet.write(row, col, grand_total_planned, bold_format)
                worksheet.write(row, col + 2, grand_total_practical, bold_format)
                worksheet.write(row, col + 4, grand_total_difference, bold_format)
                worksheet.write(row, col + 5, grand_total_var_percent, bold_format)

                row += 1

            worksheet.write(row, 0, f'{chr(65+total_initial)}.Total', bold_format)
            total_initial += 1

            col = 1
            for month in month_data:
                total_planned = month_wise_totals[month]['planned']
                total_practical = month_wise_totals[month]['practical']
                total_difference = total_planned - total_practical
                total_variance = round((total_difference / total_planned) * 100, 2) if total_planned > 0 else 0

                worksheet.write(row, col, total_planned, bold_format)
                worksheet.write(row, col + 2, total_practical, bold_format)
                worksheet.write(row, col + 4, total_difference, bold_format)
                worksheet.write(row, col + 5, total_variance, bold_format)

                col += 6
            worksheet.write(row, col, row_last_grand_total_planned, bold_format)
            worksheet.write(row, col + 2, row_last_grand_total_practical, bold_format)
            worksheet.write(row, col + 4, row_last_grand_total_difference, bold_format)
            worksheet.write(row, col + 5, row_last_grand_total_var_percent, bold_format)

            row += 1


        # Write the grand total at the end
        worksheet.write(row, 0, 'Grand-Grand Total', grand_grand_total_header_format)
        col = 1
        for month_index in range(len(month_data)):
            worksheet.write(row, col, grand_grand_total_budget[month_index], grand_grand_total_header_format)
            worksheet.write(row, col + 2, grand_grand_total_actual[month_index], grand_grand_total_header_format)
            worksheet.write(row, col + 4, grand_grand_total_difference[month_index], grand_grand_total_header_format)
            worksheet.write(row, col + 5, grand_grand_total_var_percent[month_index], grand_grand_total_header_format)
            col += 6

        for down_row in range(0, row+1):
            worksheet.set_row(down_row, 30)

        for each_col in range(0, col):
            worksheet.set_column(each_col, each_col, 12)

    def _get_budget_data(self):
        budget_lines = self.crossovered_budget_line

        # Unique set of month-year combinations
        month_year_set = set(f"{str(line['month']).zfill(2)}_{line['year']}" for line in budget_lines)

        # Sort the unique month-year combinations
        sorted_month_year = sorted(month_year_set, key=lambda x: (
        int(x.split('_')[1]), int(x.split('_')[0])))  # Sort by year, then month

        # Initialize the nested dictionary
        nested_budget = {}

        # Populate the nested dictionary
        for line in budget_lines:
            head = line.account_head.name
            coa = line.account_id.name
            month = line.month

            # Initialize head level if it doesn't exist
            if head not in nested_budget:
                nested_budget[head] = {}

            # Initialize COA level if it doesn't exist
            if coa not in nested_budget[head]:
                nested_budget[head][coa] = {}

            # Initialize month level if it doesn't exist
            if month not in nested_budget[head][coa]:
                nested_budget[head][coa][month] = {
                    'planned_amount': 0,
                    'practical_amount': 0,
                    'percentage': 0,
                    'date_to': line.date_to  # Start with the current line's `date_to`
                }

            # Accumulate values for the month
            nested_budget[head][coa][month]['planned_amount'] += line.planned_amount
            nested_budget[head][coa][month]['practical_amount'] += line.practical_amount
            nested_budget[head][coa][month]['percentage'] += line.percentage

            # Update date_to if the current line's date_to is later
            if line.date_to > nested_budget[head][coa][month]['date_to']:
                nested_budget[head][coa][month]['date_to'] = line.date_to

        # Return structured budget and sorted months
        return {'budget': nested_budget, 'month': sorted_month_year}

    def get_xlsx_report(self):
        data = self._get_budget_data()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet()


        self._format_xls(data, sheet,workbook)


        workbook.close()
        output.seek(0)
        output.read()




        attachment_id = self.env['ir.attachment'].create({
            'name': f"Budgeted Profit and Loss Statement- {_('XLSX report')}",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }

class BracAccountBudgetLines(models.Model):
    _inherit = 'crossovered.budget.lines'

    MONTH_SELECTION = [
        ('01', 'January'), ('02', 'February'), ('03', 'March'), ('04', 'April'),
        ('05', 'May'), ('06', 'June'), ('07', 'July'), ('08', 'August'),
        ('09', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December')
    ]



    account_head = fields.Many2one('crossovered.budget.account.head')

    account_id = fields.Many2one('account.account', "Account",
                                   # check_company=True,
                                   domain="[('deprecated', '=', False)]")

    month = fields.Selection(MONTH_SELECTION, string="Month", required=True)
    year = fields.Integer(string="Year", default=lambda self: datetime.now().year)
    @api.onchange('month', 'year')
    def _onchange_month(self):
        if self.month and self.year:
            month_int = int(self.month)
            _, last_day = calendar.monthrange(self.year, month_int)
            self.date_from = datetime(self.year, month_int, 1).date()
            self.date_to = datetime(self.year, month_int, last_day).date()
        else:
            self.date_from = False
            self.date_to = False

    @api.constrains('general_budget_id', 'analytic_account_id','account_id')
    def _must_have_analytical_or_budgetary_or_both(self):
        for record in self:
            if not record.analytic_account_id and not record.general_budget_id and not record.account_id:
                raise ValidationError(
                    _("You have to enter at least a budgetary position or analytic account or account on a budget line."))



    def _compute_practical_amount(self):
        # super()._compute_practical_amount()
        for line in self:
            acc_ids = line.account_id.ids
            date_to = line.date_to
            date_from = line.date_from
            if line.analytic_account_id.id:
                analytic_line_obj = self.env['account.analytic.line']
                domain = [('account_id', '=', line.analytic_account_id.id),
                          ('date', '>=', date_from),
                          ('date', '<=', date_to),
                          ]
                if acc_ids:
                    domain += [('general_account_id', 'in', acc_ids)]

                where_query = analytic_line_obj._where_calc(domain)
                analytic_line_obj._apply_ir_rules(where_query, 'read')
                from_clause, where_clause, where_clause_params = where_query.get_sql()
                select = "SELECT SUM(amount) from " + from_clause + " where " + where_clause

            else:
                aml_obj = self.env['account.move.line']
                domain = [('account_id', 'in',
                           line.account_id.ids),
                          ('date', '>=', date_from),
                          ('date', '<=', date_to),
                          ('parent_state', '=', 'posted')
                          ]
                where_query = aml_obj._where_calc(domain)
                aml_obj._apply_ir_rules(where_query, 'read')
                from_clause, where_clause, where_clause_params = where_query.get_sql()
                select = "SELECT sum(credit)-sum(debit) from " + from_clause + " where " + where_clause

            self.env.cr.execute(select, where_clause_params)
            line.practical_amount = self.env.cr.fetchone()[0] or 0.0
