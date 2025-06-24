from odoo import models


class NationalSemenStockReportXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.national_semen_stock_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        report_data = docs.fetch_data()
        company = self.env.user.company_id

        # Define formats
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
        center_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#82c5ed'
        })
        number_format = workbook.add_format({
            'border': 1, 'align': 'right', 'bg_color': '#82c5ed'
        })
        total_label_format = workbook.add_format({
            'bold': True, 'border': 1, 'align': 'center', 'bg_color': '#85f2ef'
        })
        total_number_format = workbook.add_format({
            'bold': True, 'border': 1, 'align': 'right', 'bg_color': '#85f2ef'
        })

        worksheet = workbook.add_worksheet("National Stock Report")

        worksheet.merge_range(0, 0, 0, 13, company.name, company_header_format)
        worksheet.merge_range(1, 0, 1, 13, f"{company.street}", company_address_format)
        worksheet.merge_range(2, 0, 2, 13, "National Semen Stock Report (Details)", report_format)
        worksheet.write(3, 0, f"From: {docs[0].start_date}", report_format)
        worksheet.write(3, 13, f"To: {docs[0].end_date}", report_format)

        headers = [
            "SL No", "Roadmap", "Product", "Requisition Qty",
            "BBS SC", "BBS Lab", "BBS GT",
            "MBS SC", "MBS Lab", "MBS GT",
            "Total BS Stock", "Sales Stock", "Total Distribution", "Sales Order Qty"
        ]
        for col, header in enumerate(headers):
            worksheet.write(5, col, header, report_format)

        row = 6
        sl_no = 1
        for roadmap_name, products in report_data.items():
            for product_name, product_data in products.items():
                worksheet.write(row, 0, sl_no, center_format)
                worksheet.write(row, 1, roadmap_name, center_format)
                worksheet.write(row, 2, product_name, center_format)
                worksheet.write(row, 3, product_data.get('requisition_qty', 0.0), number_format)
                worksheet.write(row, 4, product_data.get('bogura bull station_sc', 0.0), number_format)
                worksheet.write(row, 5, product_data.get('bogura bull station_lab', 0.0), number_format)
                worksheet.write(row, 6, product_data.get('bogura bull station_total', 0.0), number_format)
                worksheet.write(row, 7, product_data.get('mymensingh bull station_sc', 0.0), number_format)
                worksheet.write(row, 8, product_data.get('mymensingh bull station_lab', 0.0), number_format)
                worksheet.write(row, 9, product_data.get('mymensingh bull station_total', 0.0), number_format)
                worksheet.write(row, 10, (product_data.get('bogura bull station_total', 0.0) + product_data.get(
                    'mymensingh bull station_total', 0.0)), total_number_format)
                worksheet.write(row, 11, product_data.get('sales_stock', 0.0), number_format)
                worksheet.write(row, 12, product_data.get('distributed_qty', 0.0), number_format)
                worksheet.write(row, 13, product_data.get('sale_order_qty', 0.0), number_format)
                row += 1
                sl_no += 1

        worksheet.set_column('A:A', 6)
        worksheet.set_column('B:B', 20)
        worksheet.set_column('C:C', 25)
        worksheet.set_column('D:D', 18)
        worksheet.set_column('E:M', 14)
