# -*- coding: utf-8 -*-

import logging
from odoo import models, fields
from odoo.exceptions import UserError
import xlsxwriter

_logger = logging.getLogger(__name__)


class DamageReplacementReportXlsx(models.AbstractModel):
    _name = "report.sales_requisition.damage_replacement_report_xlxs"
    _inherit = "report.report_xlsx.abstract"

    def generate_xlsx_report(self, workbook, data, docs):
        if not docs:
            raise UserError("No matching record found")

        # Create a new worksheet
        sheet = workbook.add_worksheet('Damage Replacement Report')
        sheet.set_column(0,8, 20)  # Set column width
        header_format = workbook.add_format({'bold': True, 'align': 'center'})
        header_name_format = workbook.add_format({'bold': True, 'align': 'center', 'bg_color': '#FFF099', 'text_wrap': True})

        row_num = 0
        sheet.write(row_num, 0, f"From Date: {data['from_date']}", header_format)
        sheet.write(row_num, 8, f"To Date: {data['to_date']}", header_format)
        row_num += 1

        # Define headers
        headers = [
            'Serial No', 'Bull Station', 'Zone',
            'Region', 'ASC Name', 'Product Name',
            'Damage Quantity', 'Returned Quantity','Replace Quantity'
        ]

        # Write the headers
        for col_num, header in enumerate(headers):
            sheet.write(row_num, col_num, header, header_name_format)

        # Write the data
        row_num = row_num + 1
        for record in data['data']:
            sheet.write(row_num, 0, record['serial_no'])
            sheet.write(row_num, 1, record['bull_station'])
            sheet.write(row_num, 2, record['zone'])
            sheet.write(row_num, 3, record['region'])
            sheet.write(row_num, 4, record['asc_name'])
            sheet.write(row_num, 5, record['product_name'])
            sheet.write(row_num, 6, record['product_quantity'])
            sheet.write(row_num, 7, record['returned_quantity'])
            sheet.write(row_num, 8, record['replaced_quantity'])
            row_num += 1

        # sheet.write(row_num, 0, f"Remarks: {data['remarks']}", header_format)
