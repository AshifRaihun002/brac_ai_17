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

class BullWiseProductionXlsx(models.AbstractModel):
    _name = 'report.brac_production.bull_wise_production_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        for doc in docs:
            report_type = doc.report_type
            breed_lines = doc.action_fetch_data()

            # Create worksheet based on report type
            if report_type == 'monthly':
                worksheet = workbook.add_worksheet('Bull Monthly Production Report')
            else:
                worksheet = workbook.add_worksheet('Bull Daily Production Report')

            # Define formatting styles
            bold_format = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True})
            center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter'})
            total_format = workbook.add_format(
                {'bold': True, 'align': 'center', 'valign': 'vcenter', 'bg_color': '#FFFF99'})

            # Set column widths
            worksheet.set_column(0, 0, 12)  # SL No.
            worksheet.set_column(1, 1, 20)  # Bull ID
            # worksheet.set_column(1, 1, 20)  # Bull Name
            worksheet.set_column(2, 2, 15)  # Bull Station ID
            if report_type == 'monthly':
                worksheet.set_column(3, 3, 15)  # Blood
                worksheet.set_column(4, 4, 20)  # Division

            # Write headers
            worksheet.write(0, 0, 'SL No.', bold_format)
            worksheet.write(0, 1, 'Bull Id', bold_format)
            worksheet.write(0, 2, 'Bull Name', bold_format)
            worksheet.write(0, 3, 'Bull Station ID', bold_format)

            col = 4
            if report_type == 'monthly':
                worksheet.write(0, 4, 'Blood', bold_format)
                worksheet.write(0, 5, 'Division', bold_format)
                col = 6
                for month in breed_lines['month_data']:
                    worksheet.write(0, col, month[0], bold_format)
                    col += 1
                worksheet.write(0, col, 'Total', bold_format)

            else:  # For daily report
                for day in breed_lines['month_data']:
                    worksheet.write(0, col, day[0], bold_format)
                    col += 1
                worksheet.write(0, col, 'Total Production', bold_format)
                col += 1
                worksheet.write(0, col, 'Avg/d', bold_format)

            # Fill in data rows
            row = 1
            serial_no = 1
            for bull, data in breed_lines['row_datas'].items():
                worksheet.write(row, 0, serial_no, center_format)
                worksheet.write(row, 1, data['bull_name'], center_format)
                worksheet.write(row, 2, data['animal_name'], center_format)
                worksheet.write(row, 3, data['bull_id'], center_format)

                if report_type == 'monthly':
                    worksheet.write(row, 4, data.get('blood_precentage', 'N/A'), center_format)
                    worksheet.write(row, 5, data.get('roadmap', 'N/A'), center_format)

                    col = 6
                    row_total = 0
                    for month in breed_lines['month_data']:
                        month_value = data.get(month[0].lower(), 0)
                        worksheet.write(row, col, month_value, center_format)
                        row_total += month_value
                        col += 1

                        worksheet.write(row, col, row_total, center_format)
                else:  # Daily report logic
                    col = 4
                    total_production = 0
                    for day in breed_lines['month_data']:
                        day_value = data.get(day[0].lower(), 0)
                        worksheet.write(row, col, day_value, center_format)
                        total_production += day_value
                        col += 1

                    # Total and average for daily report
                    avg_per_day = total_production / len(breed_lines['month_data']) if breed_lines['month_data'] else 0
                    worksheet.write(row, col, total_production, total_format)
                    worksheet.write(row, col + 1, avg_per_day, total_format)

                row += 1
                serial_no += 1

            # Add total row (for monthly reports)
            if report_type == 'monthly':
                worksheet.write(row, 0, 'Grand Total', bold_format)
                worksheet.write(row, 1, '', bold_format)
                worksheet.write(row, 2, '', bold_format)
                worksheet.write(row, 3, '', bold_format)
                worksheet.write(row, 4, '', bold_format)
                worksheet.write(row, 5, '', bold_format)

                col = 6
                grand_total = 0
                for month in breed_lines['month_data']:
                    month_total = sum(data.get(month[0].lower(), 0) for bull, data in breed_lines['row_datas'].items())
                    worksheet.write(row, col, month_total, total_format)
                    grand_total += month_total
                    col += 1

                worksheet.write(row, col, grand_total, total_format)

            for down_row in range(0, row + 1):
                worksheet.set_row(down_row, 38)
