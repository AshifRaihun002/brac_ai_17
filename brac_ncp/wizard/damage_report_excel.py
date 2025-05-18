from odoo import models


class RoadmapWiseReportXlsx(models.AbstractModel):
    _name = 'report.brac_ncp.damage_report_xlsx'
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

        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#82c5ed'})
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#82c5ed'})
        date_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#82c5ed', 'num_format': 'dd-mm-yyyy'})
        total_row_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'center', 'bg_color': '#85f2ef'})
        final_row_number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#85f2ef'})

        worksheet = workbook.add_worksheet("NC Report")

        worksheet.merge_range(0, 0, 0, 7, company.name, company_header_format)
        worksheet.merge_range(1, 0, 1, 7, f"{company.street}", company_address_format)
        worksheet.merge_range(2, 0, 2, 7, f"NC Report ({docs[0].ncp_type})", report_format)
        worksheet.write(3, 0, f"From: {docs[0].from_date}", bold_format)
        worksheet.write(3, 7, f"To: {docs[0].to_date}", bold_format)
        headers = [
            "Si. No.", "Product", "Bull Name", "Bull ID", "Breed", "Bull Station", "NC Date", "Quantity of NC"
        ]

        row = 5
        for col, header in enumerate(headers):
            worksheet.write(row, col, header, report_format)

        row += 1

        sl_no = 1
        for product in report_data['report_data']:
            worksheet.write(row, 0, sl_no, center_format)
            worksheet.write(row, 1, product['product'], number_format)
            worksheet.write(row, 2, product['bull_name'], number_format)
            worksheet.write(row, 3, product['bull_id'], number_format)
            worksheet.write(row, 4, product['breed'], number_format)
            worksheet.write(row, 5, product['bull_station'], number_format)
            worksheet.write(row, 6, product['date'], date_format)
            worksheet.write(row, 7, product['quantity'], number_format)
            row += 1
            sl_no += 1

        worksheet.set_column(0, 0, 20)
        worksheet.set_column(1, 7, 15)

        worksheet.merge_range(row, 0, row, 6, "Total", total_row_format)
        worksheet.write(row, 7, sum([prod['quantity'] for prod in report_data['report_data']]), final_row_number_format)
