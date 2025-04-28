from odoo import models


class HealthCardReportXlsx(models.AbstractModel):
    _name = 'report.brac_animal_profile.health_card_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        report_data = docs._get_detailed_report_data()
        worksheet = workbook.add_worksheet("Health Card")

        header_format = workbook.add_format({'align': 'center', 'bold': True, 'bg_color': '#85f2ef', 'border': 1})
        cell_format = workbook.add_format({'align': 'center', 'border': 1, 'bold': True, 'bg_color': '#d6fcff'})

        worksheet.merge_range(0, 0, 0, 7, "Health Card", header_format)
        worksheet.merge_range(1, 0, 1, 3, "Vaccination", header_format)
        worksheet.merge_range(1, 4, 1, 7, "Deworming", header_format)

        worksheet.write(2, 0, "Animal ID", header_format)
        worksheet.write(2, 1, "Name of Vaccine", header_format)
        worksheet.write(2, 2, "Date", header_format)
        worksheet.write(2, 3, "Dose", header_format)
        worksheet.write(2, 4, "Animal ID", header_format)
        worksheet.write(2, 5, "Medicine Name", header_format)
        worksheet.write(2, 6, "Date", header_format)
        worksheet.write(2, 7, "Dose", header_format)

        row = 3
        max_rows = max(len(report_data['vaccination']), len(report_data['deworming']))

        for i in range(max_rows):
            if i < len(report_data['vaccination']):
                worksheet.write(row, 0, report_data['vaccination'][i]['bull'], cell_format)
                worksheet.write(row, 1, report_data['vaccination'][i]['name'], cell_format)
                worksheet.write(row, 2, str(report_data['vaccination'][i]['date']), cell_format)
                worksheet.write(row, 3, report_data['vaccination'][i]['dose'], cell_format)

            if i < len(report_data['deworming']):
                worksheet.write(row, 4, report_data['deworming'][i]['bull'], cell_format)
                worksheet.write(row, 5, report_data['deworming'][i]['name'], cell_format)
                worksheet.write(row, 6, str(report_data['deworming'][i]['date']), cell_format)
                worksheet.write(row, 7, report_data['deworming'][i]['dose'], cell_format)

            row += 1

