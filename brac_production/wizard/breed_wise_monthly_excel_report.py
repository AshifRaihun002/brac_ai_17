from odoo import fields, models, api
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta
import io
import xlsxwriter

class BreedMonthlyStockXlsx(models.AbstractModel):
    _name = 'report.brac_production.breed_monthly_production_xlsx'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Breed Wise Monthly Stock Report'

    def generate_xlsx_report(self, workbook, data, wizard):
        report_data = data['report_data']
        month_names = data['month_names']
        sheet = workbook.add_worksheet('Breed Stock Production Report')

        bold_center = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1})
        normal_center = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        bold = workbook.add_format({'bold': True, 'border': 1})
        border = workbook.add_format({'border': 1})

        sheet.set_column(0, 0, 25)
        sheet.set_column(1, len(month_names), 18)

        sheet.merge_range(0, 0, 0, len(month_names), f"Breed Wise Monthly Production Report", bold_center)
        sheet.write(1, 0, 'Product', bold)
        col_size = 0
        for col, month in enumerate(month_names, start=1):
            sheet.write(1, col, month.capitalize(), bold)

        row = 2
        monthly_totals = {month: 0 for month in month_names}

        for product, months in report_data.items():
            sheet.write(row, 0, product, border)
            for col, month in enumerate(month_names, start=1):
                value = months.get(month, 0)
                monthly_totals[month] += value
                sheet.write(row, col, value, normal_center)
            row += 1

        sheet.write(row, 0, 'Grand Total', bold_center)
        for col, month in enumerate(month_names, start=1):
            sheet.write(row, col, monthly_totals.get(month, 0), bold_center)



