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



    def _format_xls(self,data, worksheet,workbook):
        bold_format = workbook.add_format({'bold': True})
        center_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True  # Enable text wrapping
        })
        header_format = workbook.add_format({'bold': True, 'bg_color': '#FFC000', 'align': 'center', 'text_wrap': True})
        grand_total_header_format = workbook.add_format({'bold': True, 'bg_color': '#FCD5B4', 'align': 'center', 'text_wrap': True})

        budget = data['budget']
        month = data['month']

        # Add headers
        worksheet.write(0, 0, 'Particulars', header_format)
        worksheet.merge_range(0, 1, 0, 6, 'Grand Total', grand_total_header_format)

        header_month_col_start = 7
        header_month_col_end = 12
        for month in data['month']:
            split_month_year = month.split('_')
            worksheet.merge_range(0, header_month_col_start, 0, header_month_col_end,f"{MONTH_DICT.get(split_month_year[0])}-{split_month_year[1]}"  , grand_total_header_format)
            header_month_col_start +=1
            header_month_col_end += 6

        # col = 6
        # for month in data['month']:
        #     worksheet.write(0, col, f'{month} Planned', header_format)
        #     worksheet.write(0, col + 1, f'{month} Practical', header_format)
        #     worksheet.write(0, col + 2, f'{month} Difference', header_format)
        #     col += 3
        #
        # # Write data lines
        # row = 1
        # sl_no = 1
        # data_lines = []
        #
        # for product, values in report_data.items():
        #     worksheet.write(row, 0, sl_no, center_format)
        #     worksheet.write(row, 1, product, center_format)
        #
        #     col = 2
        #     line_data = {'product': product}
        #     for month in month_names:
        #         planned = values.get(f'{month}_planned', 0)
        #         practical = values.get(f'{month}_practical', 0)
        #         difference = values.get(f'{month}_difference', 0)
        #
        #         worksheet.write(row, col, planned, center_format)
        #         worksheet.write(row, col + 1, practical, center_format)
        #         worksheet.write(row, col + 2, difference, center_format)
        #
        #         line_data.update({
        #             f'{month}_planned': planned,
        #             f'{month}_practical': practical,
        #             f'{month}_difference': difference,
        #         })
        #
        #         col += 3
        #
        #     data_lines.append(line_data)
        #     row += 1
        #     sl_no += 1
        #
        # # Write total row for each month
        # worksheet.write(row, 0, 'Total', bold_format)
        # col = 2
        #
        # for month in month_names:
        #     total_planned = sum(line.get(f'{month}_planned', 0) for line in data_lines)
        #     total_practical = sum(line.get(f'{month}_practical', 0) for line in data_lines)
        #     total_difference = sum(line.get(f'{month}_difference', 0) for line in data_lines)
        #
        #     worksheet.write(row, col, total_planned, bold_format)
        #     worksheet.write(row, col + 1, total_practical, bold_format)
        #     worksheet.write(row, col + 2, total_difference, bold_format)
        #     col += 3
        #
        # # Adjust column sizes
        # worksheet.set_column(0, 0, 20)
        # worksheet.set_column(1, 1, 50)
        # for each_col in range(2, col):
        #     worksheet.set_column(2, each_col, 25)


    def _get_budget_data(self):
        budget_lines = self.crossovered_budget_line

        # sorted_budget_lines_month = sorted(set(budget_lines.mapped('month')))

        month_year_set = set(f"{str(line['month']).zfill(2)}_{line['year']}" for line in budget_lines)

        # Sort the unique month-year combinations
        sorted_month_year = sorted(month_year_set, key=lambda x: (
        int(x.split('_')[1]), int(x.split('_')[0])))  # Sort by year, then month

        # Print the result
        print(sorted_month_year)

        from datetime import datetime

        # Initialize the nested dictionary
        nested_budget = {}

        # Populate the nested dictionary
        for line in budget_lines:
            head = line.account_head.name
            coa = line.account_id.name
            month = line.month

            # Initialize head level as a list if it doesn't exist
            if head not in nested_budget:
                nested_budget[head] = []

            # Find existing entry for the current coa under this head
            coa_entry = next((item for item in nested_budget[head] if item['coa'] == coa), None)

            # If no entry exists, create a new one
            if not coa_entry:
                coa_entry = {
                    'coa': coa,
                    'months': {}
                }
                nested_budget[head].append(coa_entry)

            # Check if month already exists under the current coa
            if month not in coa_entry['months']:
                coa_entry['months'][month] = {
                    'planned_amount': 0,
                    'practical_amount': 0,
                    'percentage': 0,
                    'date_to': line.date_to  # Start with the current line's `date_to`
                }

            # Accumulate values for the month
            coa_entry['months'][month]['planned_amount'] += line.planned_amount
            coa_entry['months'][month]['practical_amount'] += line.practical_amount
            coa_entry['months'][month]['percentage'] += line.percentage

            # Update date_to if the current line's date_to is later
            if line.date_to > coa_entry['months'][month]['date_to']:
                coa_entry['months'][month]['date_to'] = line.date_to

        # Transform to the required format
        final_budget = {}

        # Populate the final structure
        for head, coa_list in nested_budget.items():
            final_budget[head] = {}
            for coa_entry in coa_list:
                coa = coa_entry['coa']
                final_budget[head][coa] = coa_entry['months']

        # Print the resulting nested dictionary
        import pprint
        pprint.pprint(final_budget)
            # Update the values
            # nested_budget[head][coa]['value'] += line['value']

        return {'budget':nested_budget,'month':sorted_month_year}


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
            'name': f"Lot Wise Finished Product- {_('XLSX report')}",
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
