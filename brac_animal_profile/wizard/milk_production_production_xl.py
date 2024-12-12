# -*- coding: utf-8 -*-
import logging
from datetime import datetime, date
from odoo import fields, models
from odoo.exceptions import UserError
import xlsxwriter

_logger = logging.getLogger(__name__)


class CowMilkProductionXlsx(models.AbstractModel):
    _name = 'report.brac_animal_profile.milk_production_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        # Fetch data
        milk_production_lines = data  # Get data using action_fetch_data()

        report_type = data.get('report_type', '')

        # Create worksheet based on report type (Daily or Monthly)
        worksheet_name = 'Cow Monthly Milk Production Report' if report_type == 'monthly' else 'Cow Daily Milk Production Report'
        worksheet = workbook.add_worksheet(worksheet_name)

        # Formatting
        bold_format = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True})
        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter'})
        total_format = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'bg_color': '#FFFF99'})

        # Set column widths
        worksheet.set_column(0, 0, 15)  # Cow ID
        worksheet.set_row(0, 25)  # Header row height
        col = 1
        for period in milk_production_lines.get('date_range', []):
            if report_type == 'monthly':
                worksheet.set_column(col, col, 20)  # Month column
                col += 1
            else:
                worksheet.set_column(col, col + 3, 15)  # Morning, Noon, Evening, Total for daily
                col += 4
        worksheet.set_column(col, col, 20)  # Monthly total column

        # Write the header row
        worksheet.write(0, 0, 'Cow ID', bold_format)
        col = 1
        for period in milk_production_lines.get('date_range', []):
            if report_type == 'monthly':
                worksheet.write(0, col, period, bold_format)  # Write each month as header
                col += 1
            else:
                worksheet.write(0, col, f'{period} Morning', bold_format)
                worksheet.write(0, col + 1, f'{period} Noon', bold_format)
                worksheet.write(0, col + 2, f'{period} Evening', bold_format)
                worksheet.write(0, col + 3, f'{period} Total', bold_format)
                col += 4
        worksheet.write(0, col, 'Total (ltr)', bold_format)  # Write total column at the end

        # Write data rows
        row = 1
        for cow_id, day_data in milk_production_lines.get('data', {}).items():
            worksheet.write(row, 0, cow_id, center_format)  # Write Cow ID in the first column
            col = 1
            cow_total = 0  # Track total milk production per cow

            for period in milk_production_lines.get('date_range', []):
                # Safeguard: Initialize missing keys with 0
                if period not in day_data:
                    _logger.warning(f"Missing data for period: {period} for cow: {cow_id}")
                    day_data[period] = 0

                if report_type == 'monthly':
                    # Write monthly data
                    monthly_qty = day_data.get(period, 0)
                    worksheet.write(row, col, monthly_qty, center_format)
                    cow_total += monthly_qty
                    col += 1
                else:
                    # Write daily data (Morning, Noon, Evening, Total)
                    morning_qty = day_data.get(f'{period}_morning', 0)
                    noon_qty = day_data.get(f'{period}_noon', 0)
                    evening_qty = day_data.get(f'{period}_evening', 0)
                    day_total = day_data.get(f'{period}_total', 0)

                    worksheet.write(row, col, morning_qty, center_format)
                    worksheet.write(row, col + 1, noon_qty, center_format)
                    worksheet.write(row, col + 2, evening_qty, center_format)
                    worksheet.write(row, col + 3, day_total, center_format)

                    cow_total += day_total  # Sum the total for the cow
                    col += 4

            # Write the total for the cow at the end
            worksheet.write(row, col, cow_total, total_format)
            row += 1

        # Adjust row heights for readability
        for each_row in range(0, row + 1):
            worksheet.set_row(each_row, 30)

        _logger.info("Milk production report generated successfully.")
