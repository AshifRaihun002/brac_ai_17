# -*- coding: utf-8 -*-

import logging
from datetime import datetime, date
from odoo import fields, models
from odoo.exceptions import UserError
import io
import xlsxwriter
import xlwt, base64
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Side, Font
import calendar

class BreedWiseProductionXlsx(models.AbstractModel):
    _name = 'report.brac_production.breed_wise_production_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        worksheet = workbook.add_worksheet('Breed Production Report')

        # Set formats
        bold_format = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True})
        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter'})
        total_format = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'bg_color': '#FFFF99'})

        # Set column widths
        worksheet.set_column(0, 0, 15)  # SL No.
        worksheet.set_column(1, 1, 20)  # Breed Name
        worksheet.set_column(2, 2, 15)  # Breed Id

        # Write headers
        worksheet.write(0, 0, 'SL No.', bold_format)
        worksheet.write(0, 1, 'Breed Name', bold_format)
        worksheet.write(0, 2, 'Breed Id', bold_format)

        breed_lines = docs[0].action_fetch_data()  # Fetch data based on the XML logic

        col = 3
        for bp_month in breed_lines['month_data']:
            worksheet.write(0, col, bp_month[0], bold_format)  # Month headers
            col += 1

        worksheet.write(0, col, 'Total', bold_format)  # Total column

        # Populate data rows
        row = 1
        serial_no = 1
        for breed, data in breed_lines['row_datas'].items():
            worksheet.write(row, 0, serial_no, center_format)
            worksheet.write(row, 1, data['breed_name'], center_format)
            worksheet.write(row, 2, data['breed_id'], center_format)

            col = 3
            row_total = 0
            for bp_month in breed_lines['month_data']:
                month_key = bp_month[0].lower()
                month_value = data.get(month_key, 0)
                worksheet.write(row, col, month_value, center_format)
                row_total += month_value
                col += 1

            worksheet.write(row, col, row_total, total_format)  # Row total
            row += 1
            serial_no += 1

        # Write the total row for each month
        worksheet.write(row, 0, 'Grand Total', bold_format)
        worksheet.write(row, 1, '', bold_format)
        worksheet.write(row, 2, '', bold_format)

        col = 3
        grand_total = 0
        for bp_month in breed_lines['month_data']:
            month_total = sum(data.get(bp_month[0].lower(), 0) for breed, data in breed_lines['row_datas'].items())
            worksheet.write(row, col, month_total, total_format)
            grand_total += month_total
            col += 1

        worksheet.write(row, col, grand_total, total_format)  # Grand total

        for down_row in range(0, row + 1):
            worksheet.set_row(down_row, 30)
