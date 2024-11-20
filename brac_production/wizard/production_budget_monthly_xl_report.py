# -*- coding: utf-8 -*-

import logging
from datetime import datetime, date
from odoo import fields, models
from odoo.exceptions import UserError
import io
import xlsxwriter
import xlwt, base64
# from openpyxl import Workbook
# from openpyxl.styles import Alignment, Border, Side, Font
import calendar


class AISPWiseTargetAchieveXlsx(models.AbstractModel):
    _name = 'report.brac_production.production_budget_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):

        worksheet = workbook.add_worksheet("Production Budget Monthly Excel-report")
        report_data = data['default_report_data']
        month_names = data['default_month_names']

        # Formatting
        bold_format = workbook.add_format(
            {'bold': True, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True})
        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'text_wrap': True})
        variance_center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'text_wrap': True, 'num_format': '0.00'})
        variance_total_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'text_wrap': True, 'num_format': '0.00', 'bold': True,})
        header_format = workbook.add_format(
            {'bold': True, 'bg_color': '#FFC000', 'align': 'center', 'valign': 'vcenter', 'text_wrap': True, 'border': 1, 'border_color': 'black'})

        # Write headers
        headers = ['Sl No', 'Bull Station', 'Product']

        # Write merged headers for the columns (row 0 to 1)
        col_num = 0
        for header in headers:
            worksheet.merge_range(0, col_num, 1, col_num, header, header_format)
            col_num += 1

        col = 3
        for month in month_names:
            # Merge the month name across four columns (Planned, Practical, Difference, and Variance)
            worksheet.merge_range(0, col, 0, col + 3, month, header_format)
            worksheet.write(1, col, f'Planned ({month})', header_format)
            worksheet.write(1, col + 1, f'Practical ({month})', header_format)
            worksheet.write(1, col + 2, f'Difference ({month})', header_format)
            worksheet.write(1, col + 3, f'Variance (%) ({month})', header_format)
            col += 4

        row = 2
        serial_no = 1
        for bull_station, products in report_data.items():
            for product, values in products.items():
                worksheet.write(row, 0, serial_no, center_format)
                worksheet.write(row, 1, bull_station, center_format)
                worksheet.write(row, 2, product, center_format)

                col = 3
                for month in month_names:
                    worksheet.write(row, col, values.get(f'{month}_planned', 0), center_format)
                    worksheet.write(row, col + 1, values.get(f'{month}_practical', 0), center_format)
                    worksheet.write(row, col + 2, values.get(f'{month}_difference', 0), center_format)
                    worksheet.write(row, col + 3, values.get(f'{month}_variance', 0), variance_center_format)
                    col += 4

                row += 1
                serial_no += 1

        # Write total row
        worksheet.write(row, 0, 'Total', bold_format)
        col = 3
        for month in month_names:
            total_planned = sum(
                values.get(f'{month}_planned', 0) for products in report_data.values() for values in
                products.values())
            total_practical = sum(
                values.get(f'{month}_practical', 0) for products in report_data.values() for values in
                products.values())
            total_difference = sum(
                values.get(f'{month}_difference', 0) for products in report_data.values() for values in
                products.values())
            total_variance = sum(
                values.get(f'{month}_variance', 0) for products in report_data.values() for values in
                products.values())

            worksheet.write(row, col, total_planned, bold_format)
            worksheet.write(row, col + 1, total_practical, bold_format)
            worksheet.write(row, col + 2, total_difference, bold_format)
            worksheet.write(row, col + 3, total_variance, variance_total_format)
            col += 4

        # 1st-index(2nd-row) BS+prodcuts-data:Head adjust
        # worksheet.set_row(1, 30)
        for single_row in range(0, row):
            worksheet.set_row(single_row, 30)

        # Adjust column sizes
        worksheet.set_column(0, 0, 5)  # Sl No.
        worksheet.set_column(1, 1, 20)  # Bull Station
        worksheet.set_column(2, 2, 20)  # Product
        for each_col in range(3, col):
            worksheet.set_column(each_col, each_col, 15)  # Month columns
