# -*- coding: utf-8 -*-
import xlsxwriter
from odoo import models

class EvaporationLossReportXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.evaporation_loss_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        worksheet = workbook.add_worksheet("Evaporation Loss Report(Overall)")
        report_data = docs[0].action_new_fetch_data()

        # Formatting styles
        header_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'bold': True,
            'bg_color': '#FFC000', 'border': 1, 'text_wrap': True
        })
        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        percent_format = workbook.add_format({'num_format': '0.00%', 'border': 1})

        # Title and Company Info
        company = docs[0].company_id
        worksheet.merge_range(0, 0, 0, 6, company.name, header_format)
        worksheet.merge_range(1, 0, 1, 6, f"{company.street}", header_format)

        worksheet.merge_range(2, 0, 2, 6, "Evaporation Loss Report", header_format)
        worksheet.write(3, 0, f"From: {docs[0].from_date}", bold_format)
        worksheet.write(3, 4, f"To: {docs[0].to_date}", bold_format)

        # Table Headers
        headers = [
            "ASC Name", "Opening Stock", "Total Received",
            "Total Consumption", "Total Loss", "Closing Balance",
            "Evaporation Loss (%)"
        ]
        for col_num, header in enumerate(headers):
            worksheet.write(5, col_num, header, header_format)

        # Data Rows
        row = 6
        for asc_name, values in report_data.get('data', {}).items():
            worksheet.write(row, 0, asc_name, center_format)
            worksheet.write(row, 1, values.get('opening_stock', 0), center_format)
            worksheet.write(row, 2, values.get('total_received', 0), center_format)
            worksheet.write(row, 3, values.get('total_consumption', 0), center_format)
            worksheet.write(row, 4, values.get('total_loss', 0), center_format)
            worksheet.write(row, 5, values.get('Balance', 0), center_format)
            worksheet.write(row, 6, values.get('loss_percentage', 0) / 100, percent_format)
            row += 1

        #set row sizes
        worksheet.set_row(5, 30)
        # Set column widths for readability
        worksheet.set_column(0, 0, 20)  # ASC Name
        worksheet.set_column(1, 6, 15)  # Other columns
