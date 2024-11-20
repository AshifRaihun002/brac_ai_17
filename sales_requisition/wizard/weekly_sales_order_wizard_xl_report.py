from odoo import models
from datetime import datetime
import io
import xlsxwriter

class WeeklySalesXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.weekly_sales_order_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, sales_report):
        # Formats
        bold = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'text_wrap': True})
        normal = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1, 'text_wrap': True})
        money = workbook.add_format({'num_format': '#,##0.00', 'border': 1})

        # Add a worksheet
        sheet = workbook.add_worksheet('Weekly Sales Report')

        # Set column widths
        sheet.set_column(0, 0, 10)  # Sl No.
        sheet.set_column(1, 1, 20)  # Zone
        sheet.set_column(2, 2, 20)  # Region
        sheet.set_column(3, 3, 20)  # ASC Name
        sheet.set_column(4, 4, 20)  # AISP Name
        sheet.set_column(5, 5, 10)  # AISP ID
        sheet.set_column(6, 6, 30)  # Product Name

        # Fetch the sales data from the report wizard
        sales_data = sales_report.action_fetch_data()
        week_names = list(sales_data['month_index'].keys())  # Week names are stored in month_index

        # Write report headers
        sheet.write(0, 0, 'Serial No', bold)
        sheet.write(0, 1, 'Zone', bold)
        sheet.write(0, 2, 'Region', bold)
        sheet.write(0, 3, 'ASC Name', bold)
        sheet.write(0, 4, 'AISP Name', bold)
        sheet.write(0, 5, 'AISP ID', bold)
        # sheet.write(0, 6, 'Product Name', bold)

        col_idx = 6  # Starting column for dynamic weeks
        for week in week_names:
            week_len = len(sales_data['month_index'][week])
            sheet.merge_range(0, col_idx, 0, col_idx + (week_len * 2) - 1, week.capitalize(), bold)
            for w in sales_data['month_index'][week]:
                sheet.write(1, col_idx, f'{w} Qty', bold)
                sheet.write(1, col_idx + 1, f'{w} Amount (tk)', bold)
                col_idx += 2

        # Write the sales data rows
        row = 2
        for line in sales_data['data']:
            sheet.write(row, 0, line['serial_no'], normal)
            sheet.write(row, 1, line['zone'], normal)
            sheet.write(row, 2, line['region'], normal)
            sheet.write(row, 3, line['asc_name'], normal)
            sheet.write(row, 4, line['aisp_name'], normal)
            sheet.write(row, 5, line['aisp_id'], normal)
            # sheet.write(row, 6, line['product_name'], normal)

            col_idx = 6
            for week in week_names:
                for w in sales_data['month_index'][week]:
                    qty_key = f"{week}_{w}"
                    qty = line.get(qty_key, {}).get('product_qty', 0)
                    amount = line.get(qty_key, {}).get('sale_amount', 0)
                    sheet.write(row, col_idx, qty, normal)
                    sheet.write(row, col_idx + 1, amount, money)
                    col_idx += 2

            row += 1

        # Adjust row heights for better readability
        for r in range(row):
            if r == 1:
                sheet.set_row(r, 36)
            else:
                sheet.set_row(r, 28)

        # Adjust column widths for better readability
        for c in range(col_idx):
            if c == 6:
                sheet.set_column(c, c, 30)
            else:
                sheet.set_column(c, c, 10)
