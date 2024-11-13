from odoo import models
from datetime import datetime
import xlsxwriter


class WeeklySalesRequisitionXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.weekly_sales_requisition_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, sales_report):
        # Set up the formats
        bold = workbook.add_format(
            {'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'text_wrap': True})
        normal = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        money = workbook.add_format({'num_format': '#,##0.00', 'border': 1, 'text_wrap': True})

        # Add a worksheet
        sheet = workbook.add_worksheet('Weekly Sales Requisition Report')

        # Fetch data and requisition type from the report model
        sales_data = sales_report.action_fetch_data()  # Assuming this method fetches required data
        requisition_type = sales_report.requisition_type  # Assuming you have access to this field

        # Set column widths
        sheet.set_column(0, 0, 10)  # Serial No.
        sheet.set_column(1, 1, 20)  # Zone
        sheet.set_column(2, 2, 20)  # Region
        sheet.set_column(3, 3, 20)  # ASC Name
        if requisition_type == 'material_saleable':
            sheet.set_column(4, 4, 20)  # AISP Name
            sheet.set_column(5, 5, 15)  # AISP ID
        sheet.set_column(6, 6, 20)  # Product Name

        # Write the headers
        sheet.write(0, 0, 'Sl No.', bold)
        sheet.write(0, 1, 'Zone', bold)
        sheet.write(0, 2, 'Region', bold)
        sheet.write(0, 3, 'ASC Name', bold)
        if requisition_type == 'material_saleable':
            sheet.write(0, 4, 'AISP Name', bold)
            sheet.write(0, 5, 'AISP ID', bold)
        sheet.write(0, 6 if requisition_type == 'material_saleable' else 4, 'Product Name', bold)

        # Write the weekly headers
        col_idx = 7 if requisition_type == 'material_saleable' else 5
        for month, weeks in sales_data['month_data'].items():
            # sheet.write(1, col_idx, f"{month}".capitalize(), bold)
            sheet.merge_range(0, col_idx, 0, col_idx+14 if requisition_type == 'semen_requisition' else col_idx+9, f"{month}".capitalize(), bold)
            for week in weeks:
                sheet.write(1, col_idx, f"{week}-Requisition Quantity", bold)
                sheet.write(1, col_idx + 1, f"{week}-Received Quantity", bold)
                if requisition_type == 'semen_requisition':
                    sheet.write(1, col_idx + 2, f"{week}-Distribution Quantity", bold)
                col_idx += 3 if requisition_type == 'semen_requisition' else 2

        # Write the data
        row = 2
        for line in sales_data['data']:
            sheet.write(row, 0, line['serial_no'], normal)
            sheet.write(row, 1, line['zone'], normal)
            sheet.write(row, 2, line['region'], normal)
            sheet.write(row, 3, line['asc_name'], normal)
            if requisition_type == 'material_saleable':
                sheet.write(row, 4, line['aisp_name'], normal)
                sheet.write(row, 5, line['aisp_id'], normal)
            sheet.write(row, 6 if requisition_type == 'material_saleable' else 4, line['product_name'], normal)

            col_idx = 7 if requisition_type == 'material_saleable' else 5
            for month, weeks in sales_data['month_data'].items():
                for week in weeks:
                    # Write Requisition Quantity and Received Quantity for each week
                    sheet.write(row, col_idx, line.get(f"{month}_{week}_requisition_qty", 0), money)
                    sheet.write(row, col_idx + 1, line.get(f"{month}_{week}_received_qty", 0), money)

                    # If it's a 'semen_requisition', write Distribution Quantity as well
                    if requisition_type == 'semen_requisition':
                        sheet.write(row, col_idx + 2, line.get(f"{month}_{week}_distributed_qty", 0), money)
                        col_idx += 3
                    else:
                        col_idx += 2
            row += 1

        # Set row and column widths for readability
        for row_num in range(row+1):
            sheet.set_row(row_num, 36)

        # Set column widths dynamically
        for col_num in range(col_idx+1):
            sheet.set_column(col_num, col_num, 15 if col_num >= 7 else 10)
