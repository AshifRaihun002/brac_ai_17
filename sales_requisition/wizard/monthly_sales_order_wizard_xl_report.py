from odoo import models
from datetime import datetime
import io
import xlsxwriter

class MonthlySalesXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.monthly_sales_order_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, sales_report):
        # Set up the formats
        bold = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'text_wrap': True})
        normal = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        normal_wrap = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        money = workbook.add_format({'num_format': '#,##0.00', 'border': 1,'text_wrap': True})
        bold_money = workbook.add_format({'num_format': '#,##0.00', 'border': 1, 'bold': True, 'text_wrap': True})

        # Add a worksheet
        sheet = workbook.add_worksheet('Monthly Sales Report')

        # Set column widths
        sheet.set_column(0, 0, 10)  # Sl No.
        sheet.set_column(1, 1, 20)  # ASC Name
        sheet.set_column(2, 2, 20)  # Region
        sheet.set_column(3, 3, 15)  # AISP Name
        sheet.set_column(4, 4, 10)  # AISP ID
        sheet.set_column(5, 5, 25)  # Product Name

        # Fetch data from the wizard (or model) and set headers dynamically
        sales_data = sales_report.action_fetch_data()
        month_names = list(sales_data['data'][0]['month_data'].keys())

        # Write the headers
        sheet.write(0, 0, 'Sl No.', bold)
        sheet.write(0, 1, 'Name of ASC', bold)
        sheet.write(0, 2, 'Name of Region', bold)
        sheet.write(0, 3, 'Name of AISP', bold)
        sheet.write(0, 4, 'AISP ID', bold)
        # sheet.write(0, 5, 'Product Name', bold)

        # col_idx = 6
        col_idx = 5
        for month in month_names:
            sheet.merge_range(0, col_idx, 0, col_idx + 1, month.capitalize(), bold)
            sheet.write(1, col_idx, 'Quantity', bold)
            sheet.write(1, col_idx + 1, 'Amount (tk)', bold)
            col_idx += 2

        month_totals = {month: {'product_qty': 0, 'sale_amount': 0} for month in month_names}
        # Write the sales data
        row = 2
        for line in sales_data['data']:
            sheet.write(row, 0, line['serial_no'], normal)
            sheet.write(row, 1, line['asc_name'], normal)
            sheet.write(row, 2, line['region'], normal)
            sheet.write(row, 3, line['aisp_name'], normal)
            sheet.write(row, 4, line['aisp_id'], normal)
            # sheet.write(row, 5, line['product_name'], normal_wrap)

            col_idx = 5
            for month in month_names:
                qty = line.get('month_data', {})[month].get('product_qty', 0)
                amount = line.get('month_data', {})[month].get('sale_amount', 0)
                sheet.write(row, col_idx, qty, money)
                sheet.write(row, col_idx + 1, amount, money)

                # month-total for brac sales
                month_totals[month]['product_qty'] += qty
                month_totals[month]['sale_amount'] += amount

                col_idx += 2

            row += 1

        sheet.write(row, 0, 'Total', bold)
        sheet.merge_range(row, 1, row, 4, '', bold)

        col_idx = 5
        for month in month_names:
            sheet.write(row, col_idx, month_totals[month]['product_qty'], bold_money)
            sheet.write(row, col_idx+1, month_totals[month]['sale_amount'], bold_money)
            col_idx += 2

        for single_row in range(0, row):
            sheet.set_row(single_row, 30)

        for each_col in range(0, col_idx):
            if each_col == 5:
                sheet.set_column(each_col, each_col, 20)
            else:
                sheet.set_column(each_col, each_col, 10)
