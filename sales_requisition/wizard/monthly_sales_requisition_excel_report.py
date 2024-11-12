from odoo import models
from datetime import datetime
import io
import xlsxwriter


class MonthlySalesXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.monthly_sales_requisition_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, sales_report):
        # Set up the formats
        bold = workbook.add_format(
            {'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'text_wrap': True})
        normal = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        money = workbook.add_format({'num_format': '#,##0.00', 'border': 1, 'text_wrap': True})

        # Add a worksheet
        sheet = workbook.add_worksheet('Monthly Sales Requisition Report')

        # Fetch data and requisition type from the report model
        sales_data = sales_report.action_fetch_data()
        requisition_type = sales_report.requisition_type  # Assuming you have access to this field

        # Set column widths
        sheet.set_column(0, 0, 10)  # Sl No.
        sheet.set_column(1, 1, 20)  # ASC Name
        sheet.set_column(2, 2, 20)  # Region
        sheet.set_column(3, 3, 20)  # AISP Name
        sheet.set_column(4, 4, 10)  # AISP ID
        sheet.set_column(5, 5, 25)  # Product Name

        # Write the headers
        sheet.write(0, 0, 'Sl No.', bold)
        sheet.write(0, 1, 'Name of ASC', bold)
        sheet.write(0, 2, 'Name of Region', bold)
        sheet.write(0, 3, 'Name of AISP', bold)
        sheet.write(0, 4, 'AISP ID', bold)
        sheet.write(0, 5, 'Product Name', bold)

        col_idx = 6
        # Loop through month data and create the columns dynamically
        for month in sales_data['month_data']:
            month_name_only = month.split('_')
            # merge_col_size = 3 if requisition_type == 'semen_requisition' else 2
            sheet.merge_range(0, col_idx, 0, col_idx+1,  month_name_only[0].capitalize(), bold)

            sheet.write(1, col_idx, "Requisition Quantity", bold)
            sheet.write(1, col_idx + 1, "Received Quantity", bold)
            if requisition_type == 'semen_requisition':  # Only add Distribution Quantity for semen_requisition
                sheet.write(1, col_idx + 2, "Distribution Quantity", bold)
            col_idx += 3 if requisition_type == 'semen_requisition' else 2

        # Write the sales data
        row = 2
        for line in sales_data['data']:
            sheet.write(row, 0, line['serial_no'], normal)
            sheet.write(row, 1, line['asc_name'], normal)
            sheet.write(row, 2, line['region'], normal)
            sheet.write(row, 3, line['aisp_name'], normal)
            sheet.write(row, 4, line['aisp_id'], normal)
            sheet.write(row, 5, line['product_name'], normal)

            col_idx = 6
            for month_name in sales_data['month_data']:
                if month_name == line['month']:
                    sheet.write(row, col_idx, line.get('product_qty', 0), money)
                    sheet.write(row, col_idx + 1, line.get('received_qty', 0), money)

                    # If it's a 'semen_requisition', write Distribution Quantity as well
                    if requisition_type == 'semen_requisition':
                        sheet.write(row, col_idx + 2, line.get('distributed_qty', 0), money)
                        col_idx += 3
                    else:
                        col_idx += 2
                else:
                    product_qty = 0
                    received_qty = 0
                    distributed_qty = 0

                    sheet.write(row, col_idx, product_qty, money)
                    sheet.write(row, col_idx + 1, received_qty, money)

                    if requisition_type == 'semen_requisition':
                        sheet.write(row, col_idx + 2, distributed_qty, money)
                        col_idx += 3
                    else:
                        col_idx += 2

            row += 1

        # Set row and column widths for readability
        for row_num in range(row):
            sheet.set_row(row_num, 30)

        # Set column widths dynamically
        for col_num in range(col_idx):
            sheet.set_column(col_num, col_num, 15 if col_num >= 6 else 10)
