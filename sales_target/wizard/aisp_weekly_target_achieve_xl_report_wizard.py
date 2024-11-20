from odoo import models, fields
import xlsxwriter
import calendar


class AISPWeeklyReportXlsx(models.AbstractModel):
    _name = 'report.sales_target.aisp_weekly_target_achieve_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        worksheet = workbook.add_worksheet("AISP Weekly Report")

        report_data = data['data']
        data_lines = report_data['data_lines']
        selected_months = report_data['selected_months']
        len_of_weeks = report_data.get('len_of_weeks', {})

        header_bold_format = workbook.add_format(
            {'align': 'center', 'valign': 'center', 'bold': True, 'bg_color': '#FFC000'})
        bold_format = workbook.add_format({'bold': True})
        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format({'bold': True, 'bg_color': '#FFC000', 'align': 'center'})
        percent_format = workbook.add_format({'num_format': '0.00%'})

        # Set up header
        worksheet.merge_range(0, 0, 1, 0, 'Sl No.', header_bold_format)
        worksheet.merge_range(0, 1, 1, 1, 'AISP Name', header_bold_format)
        worksheet.merge_range(0, 2, 1, 2, 'Zone', header_bold_format)
        worksheet.merge_range(0, 3, 1, 3, 'Region', header_bold_format)

        # Month-wise targets and achievements
        col = 4
        for month in selected_months:
            worksheet.write(1, col, f'Target-{month}', header_format)
            worksheet.write(1, col + 1, f'Achieve-{month}', header_format)
            worksheet.write(1, col + 2, f'%-{month}', header_format)
            col += 3

            # Weekly targets
            if month.lower() in len_of_weeks:
                week_count = len_of_weeks[month.lower()]
                for week_num in range(1, week_count + 1):
                    worksheet.write(1, col, f'Week {week_num} Target - {month}', header_format)
                    worksheet.write(1, col + 1, f'Week {week_num} Achieve - {month}', header_format)
                    worksheet.write(1, col + 2, f'Week {week_num} %- {month}', header_format)
                    col += 3

        # Cumulative target and achieve headers
        worksheet.write(1, col, 'Cumulative Target', header_format)
        worksheet.write(1, col + 1, 'Cumulative Achieve', header_format)
        worksheet.write(1, col + 2, 'Cumulative %', header_format)

        # Write data lines
        row = 3
        for line in data_lines:
            worksheet.write(row, 0, line['sl_no'], center_format)
            worksheet.write(row, 1, line.get('aisp_name', ''), center_format)
            worksheet.write(row, 2, line.get('zone', ''), center_format)
            worksheet.write(row, 3, line.get('region', ''), center_format)

            col = 4
            cumulative_target = 0
            cumulative_achieve = 0

            # Monthly data
            for month in selected_months:
                target = line.get(f'{month.lower()}_target', 0)
                achieve = line.get(f'{month.lower()}_achieve', 0)
                cumulative_target += target
                cumulative_achieve += achieve

                percent = (achieve / target) * 100 if target > 0 else 0
                worksheet.write(row, col, target, center_format)
                worksheet.write(row, col + 1, achieve, center_format)
                worksheet.write(row, col + 2, percent, percent_format)
                col += 3

                # Weekly data if applicable
                if month.lower() in len_of_weeks:
                    for week_num in range(1, len_of_weeks[month.lower()] + 1):
                        week_target = line.get(f'week_{week_num}_target', 0)
                        week_achieve = line.get(f'week_{week_num}_achieve', 0)
                        week_percent = (week_achieve / week_target) * 100 if week_target > 0 else 0

                        worksheet.write(row, col, week_target, center_format)
                        worksheet.write(row, col + 1, week_achieve, center_format)
                        worksheet.write(row, col + 2, week_percent, percent_format)
                        col += 3

            # Cumulative totals
            worksheet.write(row, col, cumulative_target, center_format)
            worksheet.write(row, col + 1, cumulative_achieve, center_format)
            cumulative_percentage = (cumulative_achieve / cumulative_target) * 100 if cumulative_target > 0 else 0
            worksheet.write(row, col + 2, cumulative_percentage, percent_format)

            row += 1

        # Set column widths for better readability
        for col in range(col + 3):  # +3 for the cumulative columns
            worksheet.set_column(col, col, 20)

        # Write totals at the bottom
        worksheet.write(row, 0, 'Total', bold_format)
        col = 4
        for month in selected_months:
            total_target = sum(line.get(f'{month.lower()}_target', 0) for line in data_lines)
            total_achieve = sum(line.get(f'{month.lower()}_achieve', 0) for line in data_lines)
            worksheet.write(row, col, total_target, bold_format)
            worksheet.write(row, col + 1, total_achieve, bold_format)
            worksheet.write(row, col + 2, 'N/A', bold_format)  # Placeholder for percentage
            col += 3

            # Weekly totals if applicable
            if month.lower() in len_of_weeks:
                for week_num in range(1, len_of_weeks[month.lower()] + 1):
                    week_total_target = sum(line.get(f'week_{week_num}_target', 0) for line in data_lines)
                    week_total_achieve = sum(line.get(f'week_{week_num}_achieve', 0) for line in data_lines)
                    worksheet.write(row, col, week_total_target, bold_format)
                    worksheet.write(row, col + 1, week_total_achieve, bold_format)
                    worksheet.write(row, col + 2, 'N/A', bold_format)  # Placeholder for percentage
                    col += 3

        total_cumulative_target = sum(line.get('total_target', 0) for line in data_lines)
        total_cumulative_achieve = sum(line.get('total_achieve', 0) for line in data_lines)

        worksheet.merge_range(row, col, row, col + 2, 'Cumulative', header_bold_format)

        worksheet.write(row, col, total_cumulative_target, bold_format)
        worksheet.write(row, col + 1, total_cumulative_achieve, bold_format)
        cumulative_total_percentage = (total_cumulative_achieve / total_cumulative_target) * 100 if total_cumulative_target > 0 else 0
        worksheet.write(row, col + 2, cumulative_total_percentage, percent_format)
