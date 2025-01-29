from odoo import models


class LabBullStockReportXlsx(models.AbstractModel):
    _name = 'report.brac_production.lab_bull_stock_report_xlsx'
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

        center_format = workbook.add_format(
            {'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#82c5ed'})
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#82c5ed'})
        total_row_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'center', 'bg_color': '#85f2ef'})
        total_row_number_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'right', 'bg_color': '#85f2ef'})
        product_name_row_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'center', 'bg_color': '#85c9f2'})
        final_row_number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#85f2ef'})

        worksheet = workbook.add_worksheet("Lab Semen Stock Report")

        worksheet.merge_range(0, 0, 0, 5, company.name, company_header_format)
        worksheet.merge_range(1, 0, 1, 5, f"{company.street}", company_address_format)
        worksheet.merge_range(2, 0, 2, 5, "Lab Semen Stock Report", report_format)
        worksheet.write(3, 0, f"From: {docs[0].from_date}", bold_format)
        worksheet.write(3, 5, f"To: {docs[0].to_date}", bold_format)

        headers = [
            "Product Name", "Animal", "Opening Quantity",
            "Total Production", "Distribution to Supply Chain", "Closing Stock"
        ]
        row = 5
        for col, header in enumerate(headers):
            worksheet.write(row, col, header, report_format)

        row += 1

        for product in report_data['report_data']:
            worksheet.merge_range(row, 0, row, 5, product['product_name'], product_name_row_format)
            row += 1

            product_opening_qty = 0
            product_manufacture_qty = 0
            product_transfer_qty = 0
            product_closing_qty = 0

            for lot in product['lots']:
                worksheet.merge_range(row, 0, row, 1, lot['lot_name'], center_format)
                worksheet.write(row, 2, lot['opening_qty'], number_format)
                worksheet.write(row, 3, lot['manufacture_qty'], number_format)
                worksheet.write(row, 4, lot['actual_transfer_to_supply_chain_qty'], number_format)
                worksheet.write(row, 5, lot['closing_qty'], number_format)

                product_opening_qty += lot['opening_qty']
                product_manufacture_qty += lot['manufacture_qty']
                product_transfer_qty += lot['actual_transfer_to_supply_chain_qty']
                product_closing_qty += lot['closing_qty']

                row += 1

            worksheet.merge_range(row, 0, row, 1, f"Total for {product['product_name']}", total_row_format)
            worksheet.write(row, 2, product_opening_qty, total_row_number_format)
            worksheet.write(row, 3, product_manufacture_qty, total_row_number_format)
            worksheet.write(row, 4, product_transfer_qty, total_row_number_format)
            worksheet.write(row, 5, product_closing_qty, total_row_number_format)
            row += 1


        worksheet.merge_range(row, 0, row, 1, "Grand Total", total_row_format)
        worksheet.write(row, 2,
                        sum([sum(lot['opening_qty'] for lot in prod['lots']) for prod in report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 3, sum([sum(lot['manufacture_qty'] for lot in prod['lots']) for prod in
                                     report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 4, sum([sum(lot['actual_transfer_to_supply_chain_qty'] for lot in prod['lots']) for prod in
                                     report_data['report_data']]),
                        final_row_number_format)
        worksheet.write(row, 5,
                        sum([sum(lot['closing_qty'] for lot in prod['lots']) for prod in report_data['report_data']]),
                        final_row_number_format)

        worksheet.set_column(0, 0, 25)
        worksheet.set_column(1, 1, 20)
        worksheet.set_column(2, 5, 15)

