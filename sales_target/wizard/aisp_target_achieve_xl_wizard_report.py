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


class AISPWiseTargetAchieveXlsx(models.AbstractModel):
    _name = 'report.sales_target.aisp_wise_target_achieve_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        worksheet = workbook.add_worksheet("AISP Wise Target & Achievement Report")

        # Get the data from the report context
        report_data = docs[0].action_fetch_data()

        no_of_months = report_data['data']['selected_months']
        data_lines = report_data['data']['data_lines']

        bold_format = workbook.add_format({'bold': True})
        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format({'bold': True, 'bg_color': '#FFC000', 'align': 'center'})

        worksheet.write(0, 0, 'Sl No.', header_format)
        worksheet.write(0, 1, 'Name of ASC', header_format)
        worksheet.write(0, 2, 'Name of Region', header_format)
        worksheet.write(0, 3, 'Name of AISP', header_format)
        worksheet.write(0, 4, 'AISP ID', header_format)

        col = 5
        for month in no_of_months:
            # Merge the month name across two columns (for target and achieve)
            worksheet.merge_range(0, col, 0, col + 1, month, header_format)
            worksheet.write(1, col, f'Target-{month}', header_format)
            worksheet.write(1, col + 1, f'Achieve-{month}', header_format)
            col += 2

            # Write G.Total, G.Achieve, and Remarks headers
        worksheet.merge_range(0, col, 0, col + 1, 'G.Total', header_format)
        worksheet.write(1, col, 'G.Target', header_format)
        worksheet.write(1, col + 1, 'G.Achieve', header_format)
        worksheet.write(0, col + 2, 'Remarks', header_format)

        # Write data lines
        row = 2
        for line in data_lines:
            worksheet.write(row, 0, line['sl_no'], center_format)
            worksheet.write(row, 1, line['asc_name'], center_format)
            worksheet.write(row, 2, line['region'], center_format)
            worksheet.write(row, 3, line['aisp_name'], center_format)
            worksheet.write(row, 4, line['aisp_id'], center_format)

            col = 5
            for month in no_of_months:
                worksheet.write(row, col, line.get(f'{month}_target', 0), center_format)
                worksheet.write(row, col + 1, line.get(f'{month}_achieve', 0), center_format)
                col += 2

            worksheet.write(row, col, line.get('total_target', 0), center_format)
            worksheet.write(row, col + 1, line.get('total_achieve', 0), center_format)
            worksheet.write(row, col + 2, line.get('remarks', ''), center_format)

            row += 1

        # Write totals
        worksheet.write(row, 0, 'Total', bold_format)
        col = 5
        for month in no_of_months:
            total_target = sum(line.get(f'{month}_target', 0) for line in data_lines)
            total_achieve = sum(line.get(f'{month}_achieve', 0) for line in data_lines)
            worksheet.write(row, col, total_target, bold_format)
            worksheet.write(row, col + 1, total_achieve, bold_format)
            col += 2

        total_g_target = sum(line.get('total_target', 0) for line in data_lines)
        total_g_achieve = sum(line.get('total_achieve', 0) for line in data_lines)
        worksheet.write(row, col, total_g_target, bold_format)
        worksheet.write(row, col + 1, total_g_achieve, bold_format)
        worksheet.write(row, col + 2, '', bold_format)

        # For Brac-sales target: columns size fixing for the all above
        for each_col in range(0, col):
            worksheet.set_column(0, each_col, 20)
