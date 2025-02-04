# -*- coding: utf-8 -*-

import json
import logging
from datetime import datetime, date
from odoo import fields, models
from odoo.exceptions import UserError
import xlsxwriter

_logger = logging.getLogger(__name__)


class BreedingAnimalStatusXlsx(models.AbstractModel):
    _name = 'report.brac_animal_profile.breeding_animal_status_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        sheet = workbook.add_worksheet('Breeding Status Report')
        bold = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1})
        center = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        number_format = workbook.add_format({'align': 'right', 'valign': 'vcenter', 'border': 1, 'num_format': '#,##0'})
        title_format = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter'})

        sheet.merge_range('A1:F1', 'Present Status of Breeding Animal', title_format)

        # Column headers
        headers = ['Sl/No.', 'Breed', 'Certified Amount', 'Trial Amount', 'Quarantine Amount', 'Total Amount']
        for col, header in enumerate(headers):
            sheet.write(1, col, header, bold)
            sheet.set_column(col, col, 20)  # Adjust column width

        report_data = docs[0].get_detailed_report_data()
        row = 2

        for data_elem in report_data['report_list']:
            sheet.write(row, 0, data_elem.get('sl_no', ''), center)
            sheet.write(row, 1, data_elem.get('breed_name', 'N/A'), center)
            sheet.write(row, 2, data_elem.get('certified_amount', 0), number_format)
            sheet.write(row, 3, data_elem.get('trial_amount', 0), number_format)
            sheet.write(row, 4, data_elem.get('quarantine_amount', 0), number_format)
            sheet.write(row, 5, data_elem.get('row_total', 0), number_format)
            row += 1
