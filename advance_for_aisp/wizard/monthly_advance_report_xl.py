# -*- coding: utf-8 -*-

import logging
from odoo import models, api
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class BracAdvanceMonthlyReport(models.AbstractModel):
    _name = "report.advance_for_aisp.brac_advance_for_aisp_monthly_xlsx"
    _inherit = "report.report_xlsx.abstract"

    def generate_xlsx_report(self, workbook, data, docs):
        if not docs:
            raise UserError("No matching record found")

        sheet = workbook.add_worksheet('Monthly Report')
        sheet.set_default_row(20)
        sheet.set_column(0, 7, 15)
        workbook.formats[0].set_font_size(11)

        bold = workbook.add_format({"bold": True, "font_size": 11})
        th_format = workbook.add_format({"bold": True, "font_size": 11, "align": "center", "valign": "vcenter"})
        merge_format = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter'})

        headers = ['Sl No.', 'Name of ASC', 'Name of Region', 'Name of AISP', 'AISP ID', 'Opening Balance', 'Deposit', 'Adjustment', 'Closing Amount']

        # Write headers
        for col_num, header in enumerate(headers):
            sheet.write(0, col_num, header, bold)

        row_num = 1
        for doc in docs:
            data_lines = doc.action_fetch_data().get('data', []).get('data_lines', [])
            for line in data_lines:
                sheet.write(row_num, 0, line.get('sl_no', ''))
                sheet.write(row_num, 1, line.get('asc', ''))
                sheet.write(row_num, 2, line.get('region', ''))
                sheet.write(row_num, 3, line.get('aisp', ''))
                sheet.write(row_num, 4, line.get('aisp_id', ''))
                sheet.write(row_num, 5, line.get('opening_balance', ''))
                sheet.write(row_num, 6, line.get('deposit', ''))
                sheet.write(row_num, 7, line.get('sale', ''))
                sheet.write(row_num, 8, line.get('closing_amount', ''))
                row_num += 1

