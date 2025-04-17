from odoo import models

class BreedingAnimalInformationXlsx(models.AbstractModel):
    _name = 'report.brac_animal_profile.breeding_animal_information_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        report_data = docs._get_detailed_report_data()
        company = self.env.user.company_id

        company_header_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'bold': True,
            'bg_color': '#ff18af', 'border': 1, 'text_wrap': True
        })

        company_address_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'bold': True,
            'bg_color': '#85c9f2', 'border': 1, 'text_wrap': True
        })

        report_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'bold': True,
            'bg_color': '#85f2ef', 'border': 1, 'text_wrap': True
        })


        worksheet = workbook.add_worksheet(f"Breeding Animal Information Report - {docs[0].bull_station_id.name}")

        worksheet.merge_range(0, 0, 0, 11, company.name, company_header_format)
        worksheet.merge_range(1, 0, 1, 11, f"{company.street}", company_address_format)
        worksheet.merge_range(2, 0, 2, 11, f"Breeding Animal Information Report - {docs[0].bull_station_id.name}", report_format)

        header_format = workbook.add_format({'align': 'center', 'bold': True, 'bg_color': '#cce5ff', 'border': 1})
        cell_format = workbook.add_format({'align': 'center', 'border': 1})

        headers = [
            'SL No', 'Bull ID', 'Name', 'Breed', 'Blood Level', 'Date of Birth',
            'Age', 'Purchase Date', 'Culling Date', 'Culling Reason',
            'Disposal Date', 'Lifetime Semen Production'
        ]

        row = 4
        for col, title in enumerate(headers):
            worksheet.write(row, col, title, header_format)

        row += 1
        for line in report_data['report_list']:
            worksheet.write(row, 0, line.get('sl_no'), cell_format)
            worksheet.write(row, 1, line.get('bull_id'), cell_format)
            worksheet.write(row, 2, line.get('name'), cell_format)
            worksheet.write(row, 3, line.get('breed'), cell_format)
            worksheet.write(row, 4, line.get('blood'), cell_format)
            worksheet.write(row, 5, line.get('dob'), cell_format)
            worksheet.write(row, 6, line.get('age'), cell_format)
            worksheet.write(row, 7, line.get('purchase_date'), cell_format)
            worksheet.write(row, 8, line.get('culling_date'), cell_format)
            worksheet.write(row, 9, line.get('culling_reason'), cell_format)
            worksheet.write(row, 10, line.get('disposal_date'), cell_format)
            worksheet.write(row, 11, line.get('total_lifetime_semen_production'), cell_format)
            row += 1
