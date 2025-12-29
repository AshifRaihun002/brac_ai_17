from odoo import models


class NationalStockReportXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.national_stock_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        report_data = docs.fetch_data()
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

        worksheet = workbook.add_worksheet("National Stock Report")

        worksheet.merge_range(0, 0, 0, 6, company.name, company_header_format)
        worksheet.merge_range(1, 0, 1, 6, f"{company.street}", company_address_format)
        worksheet.merge_range(2, 0, 2, 6, "National Stock Report", report_format)
        worksheet.write(3, 0, f"From: {docs[0].start_date}", bold_format)
        worksheet.write(3, 6, f"To: {docs[0].end_date}", bold_format)
        headers = ["SL No", "Roadmap", "Breed", "Bull", "Supply Chain Stock", "Other Supply Chain Stock", "Total SC Stock", "Lab Stock", "Total Closing"]

        row = 5
        sl_no = 1

        for bull_station_name, bs_data in report_data.items():
            worksheet.merge_range(row, 0, row, 6, f"Bull Station: {bull_station_name}", bold_format)
            row += 1

            # Write Headers for each Bull Station
            for col, header in enumerate(headers):
                worksheet.write(row, col, header, report_format)
            row += 1

            for roadmap_name, roadmap_data in bs_data.items():
                for product_name, product_data in roadmap_data.items():
                    product_sc_total = 0
                    product_other_sc_total = 0
                    product_total_sc_total = 0
                    product_lab_total = 0
                    product_cls_total = 0

                    for lot_name, lot_vals in product_data.items():
                        if lot_name == '__total__':
                            continue

                        sc_stock = lot_vals.get('sc', 0)
                        other_sc_stock = lot_vals.get('other_bs', 0)
                        total_sc_stock = lot_vals.get('total_sc', 0)
                        lab_stock = lot_vals.get('lab', 0)
                        total_closing = lot_vals.get('total', 0)

                        worksheet.write(row, 0, sl_no, center_format)
                        worksheet.write(row, 1, roadmap_name, center_format)
                        worksheet.write(row, 2, product_name, center_format)
                        worksheet.write(row, 3, lot_name, center_format)
                        worksheet.write(row, 4, sc_stock, number_format)
                        worksheet.write(row, 5, other_sc_stock, number_format)
                        worksheet.write(row, 6, total_sc_stock, number_format)
                        worksheet.write(row, 7, lab_stock, number_format)
                        worksheet.write(row, 8, total_closing, number_format)

                        sl_no += 1
                        row += 1

                        product_sc_total += sc_stock
                        product_other_sc_total += other_sc_stock
                        product_total_sc_total += total_sc_stock
                        product_lab_total += lab_stock
                        product_cls_total += total_closing

                    worksheet.merge_range(row, 0, row, 3, f"Total {product_name}", total_row_format)
                    worksheet.write(row, 4, product_sc_total, final_row_number_format)
                    worksheet.write(row, 5, product_other_sc_total, final_row_number_format)
                    worksheet.write(row, 6, product_total_sc_total, final_row_number_format)
                    worksheet.write(row, 7, product_lab_total, final_row_number_format)
                    worksheet.write(row, 8, product_cls_total, final_row_number_format)
                    row += 1

            row += 2

        worksheet.set_column('A:A', 6)  # SL No
        worksheet.set_column('B:B', 20)  # Roadmap
        worksheet.set_column('C:C', 20)  # Product
        worksheet.set_column('D:D', 15)  # Lot
        worksheet.set_column('E:G', 15)  # Quantities
