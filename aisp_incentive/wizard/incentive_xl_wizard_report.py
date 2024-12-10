# -*- coding: utf-8 -*-

import logging
from datetime import datetime, date
from odoo import fields, models
from odoo.exceptions import UserError
import io
import xlsxwriter

_logger = logging.getLogger(__name__)


class IncentiveReport(models.AbstractModel):
    _name = "report.aisp_incentive.aisp_incentive_report_xl"
    _inherit = "report.report_xlsx.abstract"

    def generate_xlsx_report(self, workbook, data, docs):

        if not docs:
            raise UserError("No matching record found")

        sheet = workbook.add_worksheet('AISP Incentive Report')
        sheet.set_default_row(20)
        sheet.set_column(0, 13, 15)
        workbook.formats[0].set_font_size(11)

        bold = workbook.add_format({"bold": True, "font_size": 11})
        th_format = workbook.add_format({"bold": True, "font_size": 11})
        th_format.set_align("center")
        th_format.set_align("vcenter")
        date_format = workbook.add_format({"num_format": "d/m/yyyy", "font_size": 11})

        headers_format = workbook.add_format(
            {"align": "center", "font_size": 16, "bold": True}
        )
        headers_format.set_align("center")
        headers_format.set_align("vcenter")

        # AIP -incentive: data fetching & print
        merge_format = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter'})
        if docs:
            doc = docs[0]
            line = doc.action_fetch_data()
            no_of_months = line.get('months', [])

        # Headers that require rowspan since "Number of Semen Sales" takes two rows
        headers = ['Sl No.', 'Zone', 'Region', 'Area Sales Centre', 'ID of AISP', 'Name of AISP']

        # Write merged headers for the columns (row 0 to 1)
        col_num = 0
        for header in headers:
            sheet.merge_range(0, col_num, 1, col_num, header, merge_format)  # Merge the header vertically
            col_num += 1

        # Merge columns for "Number of Semen Sales"
        if no_of_months:
            sheet.merge_range(0, col_num, 0, col_num + len(no_of_months) - 1, 'Number of Semen Sales', merge_format)

        # Write the month headers in the next row (row 1) under "Number of Semen Sales"
        for month in no_of_months:
            sheet.write(1, col_num, f'{month}'.capitalize(), bold)
            col_num += 1

        # Continue with other headers after the "Number of Semen Sales"
        extra_headers = ['Total', 'Avg', 'Amount', 'Signature']
        for header in extra_headers:
            sheet.merge_range(0, col_num, 1, col_num, header, merge_format)  # Merge the header vertically
            col_num += 1

        # Write data rows (starting from row 2)
        row_num = 2  # Start from row 2 to account for merged header
        for doc in docs:
            lines = doc.action_fetch_data().get('data', [])
            for line in lines:
                col_num = 0
                sheet.write(row_num, col_num, line.get('sl_no', ''))
                col_num += 1
                sheet.write(row_num, col_num, line.get('zone', ''))
                col_num += 1
                sheet.write(row_num, col_num, line.get('region', ''))
                col_num += 1
                sheet.write(row_num, col_num, line.get('asc', ''))
                col_num += 1
                sheet.write(row_num, col_num, line.get('id_of_aisp', ''))
                col_num += 1
                sheet.write(row_num, col_num, line.get('name_of_aisp', ''))
                col_num += 1

                # Write semen sales for each month
                for month in no_of_months:
                    sheet.write(row_num, col_num, line.get(month, ''))
                    col_num += 1

                # Write the rest of the columns
                sheet.write(row_num, col_num, line.get('total', ''))
                col_num += 1
                sheet.write(row_num, col_num, line.get('avg', ''))
                col_num += 1
                sheet.write(row_num, col_num, line.get('amount', ''))
                col_num += 1
                sheet.write(row_num, col_num, '')  # Signature column can be left blank or filled later
                row_num += 1
        # return self.preview_pdf_aisp_incentive("qweb-html")
