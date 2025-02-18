# -*- coding: utf-8 -*-

import logging
# import xlsxwriter
from odoo import models, fields
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class DamageReplacementReportXlsx(models.AbstractModel):
    _name = "report.sales_requisition.damage_replacement_report_xlxs"
    _inherit = "report.report_xlsx.abstract"

    def generate_xlsx_report(self, workbook, data, docs):
        if not data.get('data'):
            raise UserError("No matching records found")

        sheet = workbook.add_worksheet('Damage Replacement Report')

        header_format = workbook.add_format({'bold': True, 'align': 'center', 'text_wrap': True})
        header_middle_format = workbook.add_format({'bold': True, 'align': 'center', 'bg_color': 'cyan'})
        header_name_format = workbook.add_format({
            'bold': True, 'align': 'center',
            'bg_color': '#FFF099', 'text_wrap': True
        })

        row_num = 0
        sheet.write(row_num, 0, f"From Date: {data['from_date']}", header_format)
        row_num += 2

        headers = ['Serial No', 'Bull Station', 'Zone', 'Region']
        if data['damage_type'] not in ['damage_replacement_delivery_agent', 'damage_replacement_supply_chain']:
            headers.append('ASC Name')

        if data['damage_type'] in ['damage_replacement_aisp', 'damage_replacement_asc']:
            headers.append('AISP Name')

        if data['damage_type'] == 'damage_replacement_delivery_agent':
            headers.append('DA Name')

        headers.extend(['Product Name', 'Damage Quantity', 'Returned Quantity', 'Replace Quantity'])

        for col_num, header in enumerate(headers):
            sheet.write(row_num, col_num, header, header_name_format)

        row_num += 1
        col_index = 0
        for record in data['data']:
            col_index = 0
            sheet.write(row_num, col_index, record['serial_no'])
            col_index += 1
            sheet.write(row_num, col_index, record['bull_station'])
            col_index += 1
            sheet.write(row_num, col_index, record['zone'])
            col_index += 1
            sheet.write(row_num, col_index, record['region'])
            col_index += 1

            if data['damage_type'] not in ['damage_replacement_delivery_agent', 'damage_replacement_supply_chain']:
                sheet.write(row_num, col_index, record['asc_name'])
                col_index += 1
            if data['damage_type'] in ['damage_replacement_aisp', 'damage_replacement_asc']:
                sheet.write(row_num, col_index, record['aisp_name'])
                col_index += 1


            if data['damage_type'] == 'damage_replacement_delivery_agent':
                sheet.write(row_num, col_index, record['da_name'])
                col_index += 1

            sheet.write(row_num, col_index, record['product_name'])
            col_index += 1
            sheet.write(row_num, col_index, record['product_quantity'])
            col_index += 1
            sheet.write(row_num, col_index, record['returned_quantity'])
            col_index += 1
            sheet.write(row_num, col_index, record['replaced_quantity'])
            row_num += 1


        sheet.set_column(0, col_index, 23)
        # sheet.write(0, (0+col_index)//2, f"Damage Replacement - {' '.join(data['damage_type'].split('_')).capitalize()} type - Report", header_format)
        # sheet.write(0, (0+col_index)//2, f"{' '.join(data['damage_type'].split('_')).capitalize()} type - Report", header_middle_format)

        sheet.write(0, col_index, f"To Date: {data['to_date']}", header_format)
        sheet.merge_range(0, ((0+col_index)//2)-1, 0, ((0+col_index)//2)+1, f"{' '.join(data['damage_type'].split('_')).capitalize()} type - Report", header_middle_format)

