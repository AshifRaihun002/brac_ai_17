from odoo import models
from datetime import datetime
import io
import xlsxwriter

class SalesReportXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.detailed_sales_order_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        sales_data = docs.action_fetch_data()
        sheet = workbook.add_worksheet('Detailed Sales Report 👁')
        sheet.center_horizontally()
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
                title = "Detailed AISP-wise Monthly Brac Sales Report"
            elif detail_type == 'asc':
                title = "Detailed ASC-wise Monthly Brac Sales Report"
            elif detail_type == 'product':
                title = "Detailed Product-wise Monthly Brac Sales Report"

        sheet.merge_range('A1:L1', title, bold)

        # Date Range
        sheet.write('A2', f"From: {docs[0].from_date}", bold)
        sheet.write('L2', f"To: {docs[0].to_date}", bold)

        # Header
        headers = [
            'Sl No.', 'Order Id', 'Date Order', 'Zone',
            'Region', 'ASC Name', 'Aisp Name', 'Product Name',
            'Product Qty', 'Unit Price', 'Total Price', 'Detail Level'
        ]
        sheet.write_row('A4', headers, bold)

        # Write data
        row = 4
        # for line in docs:
        for so_line in sales_data['data']:
            row += 1
            date_order = so_line['date_order']

            if isinstance(date_order, str) and date_order:
                formatted_date = datetime.strptime(date_order, '%Y-%m-%d')
            elif not date_order:
                formatted_date = "N/A"
            else:
                formatted_date = date_order.strftime('%d/%m/%Y')

            sheet.write(row, 0, so_line.get('serial_no', ''), center_bold if so_line.get('serial_no', '') == 'Total' else center)
            sheet.write(row, 1, so_line['order_id'], center)
            sheet.write(row, 2, formatted_date, center)
            sheet.write(row, 3, so_line['zone'], center)
            sheet.write(row, 4, so_line['region'], center)
            sheet.write(row, 5, so_line['asc_name'], wrap)
            sheet.write(row, 6, so_line['aisp_name'], wrap)
            sheet.write(row, 7, so_line['product_name'], wrap_bold if so_line.get('serial_no', '') == 'Total' else wrap)
            sheet.write(row, 8, so_line['product_qty'], right_align_format_bold if so_line.get('serial_no', '') == 'Total' else right_align_format)
            sheet.write(row, 9, so_line['unit_price'], right_align_format)
            sheet.write(row, 10, so_line['total_price'], right_align_format_bold if so_line.get('serial_no', '') == 'Total' else right_align_format)
            sheet.write(row, 11, so_line['detail_level'], wrap_bold if so_line.get('serial_no', '') == 'Total' else wrap)

        # Adjust column width
        for i in range(len(headers)):
            sheet.set_column(i, i, 20)  # Adjust column width
