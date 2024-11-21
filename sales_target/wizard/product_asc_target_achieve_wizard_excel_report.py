# -*- coding: utf-8 -*-

import xlsxwriter
from odoo import models

class ProductWiseTargetAchieveXlsx(models.AbstractModel):
    _name = 'report.sales_target.product_wise_target_achieve_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        worksheet = workbook.add_worksheet("Product Wise Target vs Achievement")
        report_data = docs[0].action_fetch_data()

        no_of_months = report_data['data']['selected_months']
        data_lines = report_data['data']['data_lines']

        # Formatting styles
        header_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'bold': True, 'bg_color': '#FFC000', 'border': 1})
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        percent_format = workbook.add_format({'num_format': '0.00%', 'border': 1})
        text_wrap_format = workbook.add_format({'text_wrap': True, 'border': 1})

        # Report title
        worksheet.merge_range(0, 0, 0, 5 + 3 * len(no_of_months), "Region ASC-ASM Wise Product Sales Target & Achievement Report", header_format)

        # Column headers
        worksheet.write(2, 0, "Sl No.", header_format)
        worksheet.write(2, 1, "Name of ASC", header_format)
        worksheet.write(2, 2, "Name of Region", header_format)
        worksheet.write(2, 3, "Product Name", header_format)

        col = 4
        for month in no_of_months:
            worksheet.merge_range(1, col, 1, col + 2, month.capitalize(), header_format)
            worksheet.write(2, col, f"Target-{month}", header_format)
            worksheet.write(2, col + 1, f"Achieve-{month}", header_format)
            worksheet.write(2, col + 2, f"%-{month}", header_format)
            col += 3

        worksheet.merge_range(1, col, 1, col + 2, "Cumulative", header_format)
        worksheet.write(2, col, "Target", header_format)
        worksheet.write(2, col + 1, "Achieve", header_format)
        worksheet.write(2, col + 2, "%", header_format)

        # Data rows
        row = 3
        for line in data_lines:
            worksheet.write(row, 0, line['sl_no'], center_format)
            worksheet.write(row, 1, line['asc_name'], text_wrap_format)
            worksheet.write(row, 2, line['region'], text_wrap_format)
            worksheet.write(row, 3, line.get('product', ''), text_wrap_format)

            col = 4
            cumulative_target = 0
            cumulative_achieve = 0
            for month in no_of_months:
                target = line.get(f"{month}_target", 0)
                achieve = line.get(f"{month}_achieve", 0)
                cumulative_target += target
                cumulative_achieve += achieve

                percent = (achieve / target) if target > 0 else 0
                worksheet.write(row, col, target, center_format)
                worksheet.write(row, col + 1, achieve, center_format)
                worksheet.write(row, col + 2, percent, percent_format)
                col += 3

            cumulative_percentage = (cumulative_achieve / cumulative_target) if cumulative_target > 0 else 0
            worksheet.write(row, col, cumulative_target, center_format)
            worksheet.write(row, col + 1, cumulative_achieve, center_format)
            worksheet.write(row, col + 2, cumulative_percentage, percent_format)
            row += 1

        # Set column widths for readability
        worksheet.set_column(0, 3, 20)
        for col in range(4, col + 3):
            worksheet.set_column(col, col, 15)
