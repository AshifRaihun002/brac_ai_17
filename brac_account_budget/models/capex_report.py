import base64
import io
import xlsxwriter
from odoo import fields, models, api, _
from datetime import datetime, timedelta
import calendar
from copy import deepcopy

MONTH_DICT = {
    "1": "January", "2": "February", "3": "March",
    "4": "April", "5": "May", "6": "June", "7": "July",
    "8": "August", "9": "September", "10": "October", "11": "November", "12": "December"
}


class CapexBudgetInherit(models.Model):
    _inherit = 'brac.capex.budget'


    def prepare_capex_xls_data(self) -> dict:
        """Prepare `budget_line` data for capex xlsx data and return as dict
        NOTE:: Need to work on ``budget_percentage`` or need to calculate this variable value.
        """

        budget_line = self.budget_line_ids
        row_data_dict = {}
        grouped_data = {}
        month_list = []
        for line in budget_line:
            if line.account_id.name not in grouped_data:
                grouped_data[line.account_id.name] = []
            grouped_data[line.account_id.name].append(line)
            # Append month items in list for header
            # month_list.append(line.month)

            # Updated row data month wise
        for head_name, lines in grouped_data.items():
            for line in lines:
                month_list.append(f'{MONTH_DICT.get(line.month)}_{line.year}')
                row_data_dict.update(
                    {
                        f'{MONTH_DICT.get(line.month)}_{line.year}_{head_name}': {
                            'month': line.month,
                            'year': line.year,
                            'account_name': line.account_id.name,
                            'product_name': line.product_id.display_name,
                            # 'account_head': line.account_head_name,
                            'budget': line.budget_amount,
                            'budget_percentage': 0,
                            'actual': line.theoretical_amount,
                            'actual_percentage': ((
                                                          line.theoretical_amount * 100) / line.budget_amount) if line.budget_amount != 0 else 0,
                            'difference': line.budget_amount - line.theoretical_amount if line.theoretical_amount != 0 else 0,
                            'Variance_percentage': 100 - ((
                                                                  line.theoretical_amount * 100) / line.budget_amount) if line.budget_amount != 0 else 0,
                        }
                    }
                )
        # update month index in data dict
        # row_data_dict.update({'month_name_list': month_list})
        return row_data_dict, list(dict.fromkeys(month_list))

    @staticmethod
    def _format_capex_xls(data, month_set, bull_station, fiscal_id, sheet, workbook):
        """This script generates an Excel report for the Budgeted Capital Expenditure of BRAC AI Enterprises."""

        # Define formats for header and numbers
        header_format = workbook.add_format(
            {
                'bg_color': '#FFC000',
                'valign': 'vcenter',
                'text_wrap': True,
                'border': 1,
                'border_color': 'black'
            }
        )
        sub_header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#D3D3D3',
            'border': 1
        })
        number_format = workbook.add_format({'num_format': '#,##0.00'})

        # particulars header
        sheet.merge_range(0, 0, 0, 5, 'BRAC AI  Enterprises', header_format)
        sheet.merge_range(1, 0, 1, 5, f'Budgeted Capital Expenditure {fiscal_id.name} - {bull_station.name}',
                          header_format)
        sheet.merge_range(0, 6, 1, 10, f'CapEx_{fiscal_id.name} {bull_station.analytic_account_id.name}', header_format)
        # Set Row Height
        sheet.set_row(0, 25)
        sheet.set_row(1, 25)

        """Prepare sub header"""
        sheet.merge_range(2, 0, 3, 0, 'SL. No.', sub_header_format)
        sheet.merge_range(2, 1, 3, 1, 'Heads of Expenditure', sub_header_format)
        sheet.merge_range(2, 2, 3, 2, 'Product Name', sub_header_format)
        # Set Column Width
        sheet.set_column(2, 2, len('Product Name') + 3, None)

        # Here goes to dynamic month name
        # month_name_list = [MONTH_DICT.get(name) for name in data.get('month_name_list')]
        month_name_list = list(month_set)
        month_col = 3
        month_col_dict = {month_name_list[i]: month_col + i * 3 for i in range(len(month_name_list))}
        for _, month_name in enumerate(month_name_list, start=2):
            # sheet.merge_range(2, 2, 2, 7, 'May-2024', sub_header_format)
            sheet.merge_range(2, month_col, 2, month_col + 2, month_name, sub_header_format)
            # Here goes to dynamic month name wise subtitle
            # headers = ['Budget', '%', 'Actual', '%', 'Difference', 'Variance-%']
            headers = ['Budget',  'Actual',  'Difference']
            for col, header in enumerate(headers, start=month_col):
                sheet.write(3, col, header, sub_header_format)
                sheet.set_column(col, col, len(header) + 2, None)
            month_col += 3
        """End Prepare sub header"""

        """Write row value here for SL and Heads of Expenditure"""
        col_index = 0
        row_index = 1
        for index, row_data in enumerate(data, start=4):
            sheet.write(index, col_index, row_index)
            sheet.write(index, col_index + 1, data.get(row_data, {}).get('account_name', 'N/A'))
            sheet.write(index, col_index + 2, data.get(row_data, {}).get('product_name', 'N/A'))
            row_index += 1

        """Writes budget-related 
        (budget, budget_percentage, actual, actual_percentage, difference, and Variance_percentage)
        data to a spreadsheet based on month.
        """
        col2_index = 3
        for index, row_data in enumerate(data, start=4):
            r_data = row_data.rsplit("_", 1)[0]
            col2_index = month_col_dict.get(r_data, 3)
            sheet.write(index, col2_index, data.get(row_data, {}).get('budget', 'N/A') or 'N/A')
            # sheet.write(index, col2_index + 1, data.get(row_data, {}).get('budget_percentage', 'N/A'))
            sheet.write(index, col2_index + 1, data.get(row_data, {}).get('actual', 'N/A'))
            # sheet.write(index, col2_index + 3, data.get(row_data, {}).get('actual_percentage', 'N/A'))
            sheet.write(index, col2_index + 2, data.get(row_data, {}).get('difference', 'N/A'))
            # sheet.write(index, col2_index + 5, data.get(row_data, {}).get('Variance_percentage', 'N/A'))
            col2_index += 3

    def generate_capex_xlsx_report(self):
        """This function encapsulates the entire process of generating a CapEx budget report in Excel format,
        formatting it, saving/downloading the report.
        """
        data, month_set = self.prepare_capex_xls_data()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        # Add Work Sheet with name
        sheet = workbook.add_worksheet('CAPEX Budget Report')

        self._format_capex_xls(data, month_set, self.bull_station_id, self.fiscal_id, sheet, workbook)
        workbook.close()
        output.seek(0)
        output.read()
        attachment_id = self.env['ir.attachment'].create({
            'name': f"CAPEX Budget Report- {_('XLSX report')}",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }
