from odoo import models


class VieEvaporationLossReportXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.vie_evaporation_report_xlsx'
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
        total_row_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'center', 'bg_color': '#85f2ef'})
        final_row_number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#85f2ef'})

        worksheet = workbook.add_worksheet("VIE Evaporation Loss Report")

        worksheet.merge_range(0, 0, 0, 7, company.name, company_header_format)
        worksheet.merge_range(1, 0, 1, 7, f"{company.street}", company_address_format)
        worksheet.merge_range(2, 0, 2, 7, "VIE Evaporation Loss Report", report_format)
        worksheet.write(3, 0, f"From: {docs[0].from_date}", bold_format)
        worksheet.write(3, 7, f"To: {docs[0].to_date}", bold_format)
        headers = [
            "Product Name", "Opening Quantity", "Received Quantity",
            "Distribution to ASC", "Distribution to Lab", "Distribution to Supply Chain", "Evaporation Loss",
            "Evaporation Loss (%)"
        ]

        row = 5
        for col, header in enumerate(headers):
            worksheet.write(row, col, header, report_format)

        row += 1

        for product in report_data['report_data']:
            worksheet.write(row, 0, product['product_name'], center_format)
            worksheet.write(row, 1, product['opening_qty'], number_format)
            worksheet.write(row, 2, product['received_qty'], number_format)
            worksheet.write(row, 3, product['distribution_to_asc'], number_format)
            worksheet.write(row, 4, product['distribution_to_labs'], number_format)
            worksheet.write(row, 5, product['distribution_to_supply_chain'], number_format)
            worksheet.write(row, 6, product['evaporation_loss_qty'], number_format)
            worksheet.write(row, 7, product['evaporation_loss_percentage'], number_format)
            row += 1

        worksheet.set_column(0, 0, 20)
        worksheet.set_column(1, 7, 15)

        worksheet.write(row, 0, "Total", total_row_format)
        worksheet.write(row, 1, sum([prod['opening_qty'] for prod in report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 2, sum([prod['received_qty'] for prod in report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 3, sum([prod['distribution_to_asc'] for prod in report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 4,
                        sum([prod['distribution_to_labs'] for prod in report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 5,
                        sum([prod['distribution_to_supply_chain'] for prod in report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 6,
                        sum([prod['evaporation_loss_qty'] for prod in report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 7,
                        sum([prod['evaporation_loss_percentage'] for prod in report_data['report_data']]),
                        final_row_number_format)
