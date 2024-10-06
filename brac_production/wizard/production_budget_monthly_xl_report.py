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


class AISPWiseTargetAchieveXlsx(models.AbstractModel):
    _name = 'report.brac_production.production_budget_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):

        worksheet = workbook.add_worksheet("Production Budget Monthly Xl-report")
        report_data = data['default_report_data']
        month_names = data['default_month_names']

        # Add formats
        bold_format = workbook.add_format({'bold': True})
        center_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True  # Enable text wrapping
        })
        header_format = workbook.add_format({'bold': True, 'bg_color': '#FFC000', 'align': 'center', 'text_wrap': True})

        # Add headers
        worksheet.write(0, 0, 'Sl No.', header_format)
        worksheet.write(0, 1, 'Product', header_format)

        col = 2
        for month in month_names:
            worksheet.write(0, col, f'{month} Planned', header_format)
            worksheet.write(0, col + 1, f'{month} Practical', header_format)
            worksheet.write(0, col + 2, f'{month} Difference', header_format)
            col += 3

        # Write data lines
        row = 1
        sl_no = 1
        data_lines = []

        for product, values in report_data.items():
            worksheet.write(row, 0, sl_no, center_format)
            worksheet.write(row, 1, product, center_format)

            col = 2
            line_data = {'product': product}
            for month in month_names:
                planned = values.get(f'{month}_planned', 0)
                practical = values.get(f'{month}_practical', 0)
                difference = values.get(f'{month}_difference', 0)

                worksheet.write(row, col, planned, center_format)
                worksheet.write(row, col + 1, practical, center_format)
                worksheet.write(row, col + 2, difference, center_format)

                line_data.update({
                    f'{month}_planned': planned,
                    f'{month}_practical': practical,
                    f'{month}_difference': difference,
                })

                col += 3

            data_lines.append(line_data)
            row += 1
            sl_no += 1

        # Write total row for each month
        worksheet.write(row, 0, 'Total', bold_format)
        col = 2

        for month in month_names:
            total_planned = sum(line.get(f'{month}_planned', 0) for line in data_lines)
            total_practical = sum(line.get(f'{month}_practical', 0) for line in data_lines)
            total_difference = sum(line.get(f'{month}_difference', 0) for line in data_lines)

            worksheet.write(row, col, total_planned, bold_format)
            worksheet.write(row, col + 1, total_practical, bold_format)
            worksheet.write(row, col + 2, total_difference, bold_format)
            col += 3

        # Adjust column sizes
        worksheet.set_column(0, 0, 20)
        worksheet.set_column(1, 1, 50)
        for each_col in range(2, col):
            worksheet.set_column(2, each_col, 25)

