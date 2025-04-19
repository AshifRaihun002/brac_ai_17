from odoo import models
from datetime import datetime
import io
import xlsxwriter


class SalesReportXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.summary_sales_order_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        sales_data = docs.action_fetch_data()
        sheet = workbook.add_worksheet('Summary Sales Report 👁')
        sheet.center_horizontally()

        # Formatting
        bold = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter'})
        center = workbook.add_format({'align': 'center'})
        center_bold = workbook.add_format({'align': 'center', 'bold': True})
        right_align_format = workbook.add_format({'align': 'right'})
        right_align_format_bold = workbook.add_format({'align': 'right', 'bold': True})
        wrap = workbook.add_format({'text_wrap': True})
        wrap_bold = workbook.add_format({'text_wrap': True, 'bold': True})

        # Title
        report_type = docs[0].report_type
        detail_type = docs[0].detail_type
        title = ""

        if report_type != 'weekly':
            if detail_type == 'aisp':
                title = "Summary AISP-wise Monthly Brac Sales Report"
            elif detail_type == 'asc':
                title = "Summary ASC-wise Monthly Brac Sales Report"
            elif detail_type == 'product':
                title = "Summary Product-wise Monthly Brac Sales Report"

        sheet.merge_range('A1:E1', title, bold)

        # Date Range
        sheet.write('A2', f"From: {docs[0].from_date}", bold)
        sheet.write('E2', f"To: {docs[0].to_date}", bold)

        # Header for Summary Report
        headers = [
            'Sl No.',   'Zone', 'Region', 'ASC Name',   'Product Name', 'Product Qty', 'Total Price', 'Detail Level'
        ]
        sheet.write_row('A4', headers, bold)

        # Write data
        row = 4
        for so_line in sales_data['data']:
            if so_line.get('serial_no') == 'Total' or so_line.get('product_name'):
                row += 1
                sheet.write(row, 0, so_line.get('serial_no', ''),
                            center_bold if so_line.get('serial_no', '') == 'Total' else center)
                sheet.write(row, 1, so_line.get('zone', ''),
                            center_bold if so_line.get('serial_no', '') == 'Total' else center)
                sheet.write(row, 2, so_line.get('region', ''),
                            center_bold if so_line.get('serial_no', '') == 'Total' else center)
                sheet.write(row, 3, so_line.get('asc_name', ''),
                            center_bold if so_line.get('serial_no', '') == 'Total' else center)
                sheet.write(row, 4, so_line['product_name'],
                            wrap_bold if so_line.get('serial_no', '') == 'Total' else wrap)
                sheet.write(row, 5, so_line['product_qty'],
                            right_align_format_bold if so_line.get('serial_no', '') == 'Total' else right_align_format)
                sheet.write(row, 6, so_line['total_price'],
                            right_align_format_bold if so_line.get('serial_no', '') == 'Total' else right_align_format)
                sheet.write(row, 7, so_line['detail_level'],
                            wrap_bold if so_line.get('serial_no', '') == 'Total' else wrap)

        # Adjust column width for the summary
        sheet.set_column('A:A', 15)  # Sl No.
        sheet.set_column('B:B', 15)  # Zone
        sheet.set_column('C:C', 15)  # Region
        sheet.set_column('D:D', 15)  # ASC Name
        sheet.set_column('E:E', 30)  # Product Name
        sheet.set_column('F:F', 15)  # Product Qty
        sheet.set_column('G:G', 20)  # Total Price
        sheet.set_column('H:H', 25)  # Detail Level
