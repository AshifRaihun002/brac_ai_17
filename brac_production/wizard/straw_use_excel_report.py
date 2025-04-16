from odoo import models


class StrawUseReportXlsx(models.AbstractModel):
    _name = 'report.brac_production.straw_use_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        report_data = docs.action_fetch_data()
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

        center_format = workbook.add_format(
            {'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#82c5ed'})
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#82c5ed'})
        total_row_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'center', 'bg_color': '#85f2ef'})
        final_row_number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#85f2ef'})

        worksheet = workbook.add_worksheet(f"Straw Use Report - {docs[0].bull_station_id.name}")

        worksheet.merge_range(0, 0, 0, 1, company.name, company_header_format)
        worksheet.merge_range(1, 0, 1, 1, f"{company.street}", company_address_format)
        worksheet.merge_range(2, 0, 2, 1, f"Straw Use Report - {docs[0].bull_station_id.name}", report_format)
        worksheet.write(3, 0, f"From: {docs[0].from_date}", bold_format)
        worksheet.write(3, 1, f"To: {docs[0].to_date}", bold_format)

        headers = ["Product Name", "Consumption Quantity"]

        row = 5
        for col, header in enumerate(headers):
            worksheet.write(row, col, header, report_format)

        row += 1
        total_consumption = 0
        for product in report_data['report_data']:
            worksheet.write(row, 0, product['product_name'], center_format)
            worksheet.write(row, 1, product['consumption_qty'], number_format)
            total_consumption += product['consumption_qty']
            row += 1

        # Adding total row
        worksheet.write(row, 0, "Total", total_row_format)
        worksheet.write(row, 1, total_consumption, final_row_number_format)


