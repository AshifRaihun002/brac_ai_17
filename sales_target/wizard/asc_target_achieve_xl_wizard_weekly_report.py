# -*- coding: utf-8 -*-

import logging
from datetime import datetime
from odoo import fields, models
from odoo.exceptions import UserError
import io
import xlsxwriter
import calendar


class ASCASMWiseTargetAchieveXlsx(models.AbstractModel):
    _name = 'report.sales_target.asc_asm_weekly_target_achieve_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        worksheet = workbook.add_worksheet("ASC ASM Wise Target & Achievement Report")

        report_data = docs[0].action_fetch_data()
        no_of_months = report_data['data']['selected_months']
        data_lines = report_data['data']['data_lines']
        len_of_weeks = report_data['data'].get('len_of_weeks', {})

        header_bold_format_top = workbook.add_format({'align': 'center', 'valign': 'center', 'bold': True, 'bg_color': '#d8f5ff', 'border': 1})
        header_bold_format = workbook.add_format({'align': 'center', 'valign': 'center', 'bold': True, 'bg_color': '#FFC000', 'border': 1})
        bold_format = workbook.add_format({'bold': True})
        bold_format_total = workbook.add_format({'bold': True, 'align': 'right'})
        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format({'bold': True, 'bg_color': '#FFC000', 'align': 'center'})
        percent_format = workbook.add_format({'num_format': '0.00%'})

        # Set up header
        worksheet.merge_range(0, 0, 1, 0, 'Sl No.', header_bold_format)
        worksheet.merge_range(0, 1, 1, 1, 'Name of ASM', header_bold_format)
        worksheet.merge_range(0, 2, 1, 2, 'Name of ASC', header_bold_format)
        worksheet.merge_range(0, 3, 1, 3, 'Name of Region', header_bold_format)
        worksheet.merge_range(0, 4, 1, 4, 'AISP ID', header_bold_format)

        # Month-wise targets and achievements
        col = 5
        # for month in no_of_months:
            # worksheet.write(1, col, f'Target-{month}', header_format)
            # worksheet.write(1, col + 1, f'Achieve-{month}', header_format)
            # worksheet.write(1, col + 2, f'%-{month}', header_format)
            # col += 3

    # Weekly targets if ASC type is weekly
        for month in no_of_months:
            worksheet.merge_range(0, col, 0, col+14, month.capitalize(), header_bold_format_top)
            if data_lines and all('week_data' in line[month] for line in data_lines):

                # week_count = len_of_weeks.get(month.lower(), 0)

                #default static count of weeks --> set to: 5
                week_count = 5
                for week_num in range(1, week_count + 1):
                    worksheet.write(1, col, f'Week {week_num}\n Target - {month}', header_format)
                    worksheet.write(1, col + 1, f'Week {week_num}\n Achieve - {month}', header_format)
                    worksheet.write(1, col + 2, f'Week {week_num}\n %- {month}', header_format)
                    col += 3

        # Cumulative target, achieve
        # worksheet.write(1, col, 'Target', header_format)
        # worksheet.write(1, col + 1, 'Achieve', header_format)
        # worksheet.write(1, col + 2, '%', header_format)

        # Write data lines
        row = 3
        for line in data_lines:
            worksheet.write(row, 0, line['sl_no'], center_format)
            worksheet.write(row, 1, line['asm_name'], center_format)
            worksheet.write(row, 2, line['asc_name'], center_format)
            worksheet.write(row, 3, line['region'], center_format)
            worksheet.write(row, 4, line['aisp_no'], center_format)

            col = 5
            # cumulative_target = 0
            # cumulative_achieve = 0
            for month in no_of_months:
                # target = line.get(f'{month}_target', 0)
                # achieve = line.get(f'{month}_achieve', 0)
                # cumulative_target += target
                # cumulative_achieve += achieve
                #
                # percent = (achieve / target) * 100 if target > 0 else 0
                # worksheet.write(row, col, target, center_format)
                # worksheet.write(row, col + 1, achieve, center_format)
                # worksheet.write(row, col + 2, percent, percent_format)

                # col += 3

                # Weekly data
                # if 'week_data' in line:
                if 'week_data' in line[month]:
                    # for week_num in range(1, len_of_weeks.get(month.lower(), 0) + 1):
                    for week_num in range(1, len(line[month].get('week_names', []))+1):
                        week_target = line[month]['week_data'].get(f'week{week_num}_target', 0)
                        week_achieve = line[month]['week_data'].get(f'week{week_num}_achieve', 0)
                        week_percent = (week_achieve / week_target) * 100 if week_target > 0 else 0

                        worksheet.write(row, col, week_target, center_format)
                        worksheet.write(row, col + 1, week_achieve, center_format)
                        worksheet.write(row, col + 2, week_percent, percent_format)
                        col += 3

            # Cumulative totals
            # worksheet.write(row, col, line.get('total_target', 0), center_format)
            # worksheet.write(row, col + 1, line.get('total_achieve', 0), center_format)
            # cumulative_percentage = (line.get('total_achieve', 0) / line.get('total_target', 1)) * 100
            # worksheet.write(row, col + 2, cumulative_percentage, percent_format)

            row += 1

        # Set row widths
        worksheet.set_row(1, 30)

        # Set column widths
        for col in range(col + 3):  # +3 for the cumulative columns
            worksheet.set_column(col, col, 20)

        # Optionally write totals at the bottom
        worksheet.write(row, 4, 'Total', bold_format_total)
        col = 5

        for month in no_of_months:
            # total_target = sum(line.get(f'{month}_target', 0) for line in data_lines)
            # total_achieve = sum(line.get(f'{month}_achieve', 0) for line in data_lines)
            # worksheet.write(row, col, total_target, bold_format)
            # worksheet.write(row, col + 1, total_achieve, bold_format)
            # worksheet.write(row, col + 2, 'N/A', bold_format)  # Placeholder for percentage
            # col += 3

            # Write weekly totals
            if 'week_data' in data_lines[0][month]:
                for week_num in range(1, len(data_lines[0][month].get('week_names', []))+1):
                    week_total_target = sum(line[month]['week_data'].get(f'week{week_num}_target', 0) for line in data_lines)
                    week_total_achieve = sum(
                        line[month]['week_data'].get(f'week{week_num}_achieve', 0) for line in data_lines)
                    worksheet.write(row, col, week_total_target, bold_format)
                    worksheet.write(row, col + 1, week_total_achieve, bold_format)
                    worksheet.write(row, col + 2, 'N/A', bold_format)  # Placeholder for percentage
                    col += 3

        # total_g_target = sum(line.get('total_target', 0) for line in data_lines)
        # total_g_achieve = sum(line.get('total_achieve', 0) for line in data_lines)

        # worksheet.merge_range(0, col, 0, col + 2, 'Cumulative', header_bold_format)

        # worksheet.write(row, col, total_g_target, bold_format)
        # worksheet.write(row, col + 1, total_g_achieve, bold_format)
        # worksheet.write(row, col + 2, 'N/A', bold_format)  # Placeholder for cumulative percentage
