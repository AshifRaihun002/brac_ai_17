from odoo import models
from collections import defaultdict
from datetime import datetime
import io
import xlsxwriter


class SalesReportXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.summary_sales_order_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        sales_data = docs.action_fetch_data()
        sheet = workbook.add_worksheet('Summary Sales Report 👁')
        sheet.center_horizontally()

        # Formatting
        bold = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter'})
        center = workbook.add_format({'align': 'center'})
        center_bold = workbook.add_format({'align': 'center', 'bold': True})
        right_align_format = workbook.add_format({'align': 'right'})
        right_align_format_bold = workbook.add_format({'align': 'right', 'bold': True})
        wrap = workbook.add_format({'text_wrap': True})
        wrap_bold = workbook.add_format({'text_wrap': True, 'bold': True})

        # Title
        report_type = docs[0].report_type
        detail_type = docs[0].detail_type
        title = ""

        if report_type != 'weekly':
            if detail_type == 'aisp':
                title = "Summary AISP-wise Monthly Brac Sales Report"
            elif detail_type == 'asc':
                title = "Summary ASC-wise Monthly Brac Sales Report"
            elif detail_type == 'product':
                title = "Summary Product-wise Monthly Brac Sales Report"
        if detail_type == 'aisp':
            pivot_data = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))  # [qty, amount]
            am_names = {}
            asc_names = {}

            for line in sales_data['data']:
                if not line:
                    continue
                aisp = line.get('aisp_name', '')
                asc = line.get('asc_name', '')
                am = line.get('am_name') or asc
                prod = line.get('product_name', '')
                qty = line.get('product_qty', 0.0)
                amt = line.get('total_price', 0.0)

                key = (aisp, asc)  # key per AISP
                pivot_data[key][prod][0] += qty
                pivot_data[key][prod][1] += amt
                am_names[key] = am
                asc_names[key] = asc

            # 2. Unique products and columns
            all_products = sorted({p for pdata in pivot_data.values() for p in pdata})
            col_count = 4 + len(all_products) * 2 + 2  # 4 fixed cols + products + totals

            # 3. Write headers (with 2-level product columns)
            row_offset = 4
            sheet.merge_range(row_offset - 4, 0, row_offset - 4, col_count - 1, title, bold)
            sheet.merge_range(row_offset - 3, 0, row_offset - 3, 1, f"From: {docs[0].from_date}", bold)
            sheet.merge_range(row_offset - 3, col_count - 2, row_offset - 3, col_count - 1, f"To: {docs[0].to_date}",
                              bold)

            # sheet.merge_range(row_offset, 0, row_offset + 1, 0, 'SL No', bold)
            # sheet.merge_range(row_offset, 1, row_offset + 1, 1, 'Name of AM', bold)
            # sheet.merge_range(row_offset, 2, row_offset + 1, 2, 'Name of ASC', bold)
            # sheet.merge_range(row_offset, 3, row_offset + 1, 3, 'AISP Name', bold)

            for i, prod in enumerate(all_products):
                col_start = 4 + i * 2
                sheet.merge_range(row_offset, col_start, row_offset, col_start + 1, prod, bold)
                sheet.write(row_offset + 1, col_start, 'Qty', bold)
                sheet.write(row_offset + 1, col_start + 1, 'Amount', bold)

            # sheet.write(row_offset, 4 + len(all_products) * 2, 'Grand Total Qty', bold)
            # sheet.write(row_offset, 4 + len(all_products) * 2 + 1, 'Grand Total Amount', bold)

            # 4. Fill data
            row = row_offset + 2
            for idx, (asc, aisp) in enumerate(pivot_data):
                if idx + 1 == len(pivot_data):
                    continue
                am = am_names[(asc, aisp)]
                sheet.write(row, 0, idx + 1, center)
                sheet.write(row, 1, am, center)
                sheet.write(row, 2, asc, center)
                sheet.write(row, 3, aisp, center)

                total_qty = 0.0
                total_amt = 0.0
                for j, prod in enumerate(all_products):
                    qty, amt = pivot_data[(asc, aisp)].get(prod, [0.0, 0.0])
                    sheet.write(row, 4 + j * 2, qty, right_align_format)
                    sheet.write(row, 4 + j * 2 + 1, amt, right_align_format)
                    total_qty += qty
                    total_amt += amt

                sheet.write(row, 4 + len(all_products) * 2, total_qty, right_align_format_bold)
                sheet.write(row, 4 + len(all_products) * 2 + 1, total_amt, right_align_format_bold)
                row += 1

            # 5. Grand Total Row
            sheet.write(row, 0, 'Grand Total', center_bold)
            for col in range(1, 4):
                sheet.write(row, col, '', center_bold)

            # for j, prod in enumerate(all_products):
            #     total_qty = sum(pivot_data[k][prod][0] for k in pivot_data)
            #     total_amt = sum(pivot_data[k][prod][1] for k in pivot_data)
            #     sheet.write(row, 4 + j * 2, total_qty, right_align_format_bold)
            #     sheet.write(row, 4 + j * 2 + 1, total_amt, right_align_format_bold)

            gt_qty = sum(sum(p[0] for p in d.values()) for d in pivot_data.values())
            gt_amt = sum(sum(p[1] for p in d.values()) for d in pivot_data.values())
            sheet.write(row, 4 + len(all_products) * 2, gt_qty, right_align_format_bold)
            sheet.write(row, 4 + len(all_products) * 2 + 1, gt_amt, right_align_format_bold)

            # 6. Column width
            for col in range(col_count):
                sheet.set_column(col, col, 18)

        if detail_type == 'product':
            # Pivot structure for breed-wise semen data
            pivot_data = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))  # [qty, amount]
            am_names = {}
            for line in sales_data['data']:
                asc = line['asc_name']
                prod = line['product_name']
                if '(BBS)' in prod:
                    prod = prod.replace('(BBS)', '')
                if '(MBS)' in prod:
                    prod = prod.replace('(MBS)', '')

                qty = line.get('product_qty', 0.0)
                amt = line.get('total_price', 0.0)
                am = line.get('region', '')
                am_names[asc] = am
                pivot_data[asc][prod][0] += qty
                pivot_data[asc][prod][1] += amt

            # Step 2: Define products and column layout
            all_products = sorted({p for d in pivot_data.values() for p in d})
            columns = ['SL No', 'Name of region', 'Name of ASC']
            col_count = 3 + len(all_products) * 2 + 2  # +2 for Grand Total Qty and Amount

            # Step 3: Multi-header: first row product names (merged), second row: 'Qty' and 'Amount'
            row_offset = 4
            sheet.merge_range(row_offset - 4, 0, row_offset - 4, col_count - 1, title, bold)
            sheet.merge_range(row_offset - 3, 0, row_offset - 3, 1, f"From: {docs[0].from_date}", bold)
            sheet.merge_range(row_offset - 3, col_count - 2, row_offset - 3, col_count - 1, f"To: {docs[0].to_date}",
                              bold)

            sheet.merge_range(row_offset, 0, row_offset + 1, 0, 'SL No', bold)
            sheet.merge_range(row_offset, 1, row_offset + 1, 1, 'Name of Region', bold)
            sheet.merge_range(row_offset, 2, row_offset + 1, 2, 'Name of ASC', bold)

            for i, prod in enumerate(all_products):
                base_col = 3 + i * 2
                sheet.merge_range(row_offset, base_col, row_offset, base_col + 1, prod, bold)
                sheet.write(row_offset + 1, base_col, 'Qty', bold)
                sheet.write(row_offset + 1, base_col + 1, 'Amount', bold)

            sheet.write(row_offset, 3 + len(all_products) * 2, 'Grand Total Qty', bold)
            sheet.write(row_offset, 3 + len(all_products) * 2 + 1, 'Grand Total Amount', bold)

            # Step 4: Write data rows
            row = row_offset + 2
            for idx, asc in enumerate(pivot_data):
                sheet.write(row, 0, idx + 1, center)
                sheet.write(row, 1, am_names[asc], center)
                sheet.write(row, 2, asc, center)
                total_qty = 0.0
                total_amt = 0.0
                for j, prod in enumerate(all_products):
                    qty, amt = pivot_data[asc][prod]
                    sheet.write(row, 3 + j * 2, qty, right_align_format)
                    sheet.write(row, 3 + j * 2 + 1, amt, right_align_format)
                    total_qty += qty
                    total_amt += amt
                sheet.write(row, 3 + len(all_products) * 2, total_qty, right_align_format_bold)
                sheet.write(row, 3 + len(all_products) * 2 + 1, total_amt, right_align_format_bold)
                row += 1

            # Step 5: Grand total row
            sheet.write(row, 0, 'Grand Total', center_bold)
            sheet.write(row, 1, '', center_bold)
            sheet.write(row, 2, '', center_bold)
            for j, prod in enumerate(all_products):
                total_qty = sum(pivot_data[asc][prod][0] for asc in pivot_data)
                total_amt = sum(pivot_data[asc][prod][1] for asc in pivot_data)
                sheet.write(row, 3 + j * 2, total_qty, right_align_format_bold)
                sheet.write(row, 3 + j * 2 + 1, total_amt, right_align_format_bold)

            gt_qty = sum(sum(v[0] for v in d.values()) for d in pivot_data.values())
            gt_amt = sum(sum(v[1] for v in d.values()) for d in pivot_data.values())
            sheet.write(row, 3 + len(all_products) * 2, gt_qty, right_align_format_bold)
            sheet.write(row, 3 + len(all_products) * 2 + 1, gt_amt, right_align_format_bold)

            # Step 6: Adjust column width
            for col in range(col_count):
                sheet.set_column(col, col, 18)
        else:
            sheet.merge_range('A1:E1', title, bold)

            # Date Range
            sheet.write('A2', f"From: {docs[0].from_date}", bold)
            sheet.write('E2', f"To: {docs[0].to_date}", bold)

            # Header for Summary Report
            if detail_type != 'aisp':
                headers = [
                    'Sl No.', 'Zone', 'Region', 'ASC Name', 'Product Name', 'Product Qty', 'Total Price', 'Detail Level'
                ]
            else:
                headers = [
                    'Sl No.', 'Zone', 'Region', 'ASC Name', 'AISP Name', 'Product Name', 'Product Qty', 'Total Price',
                    'Detail Level'
                ]
            sheet.write_row('A4', headers, bold)

            # Write data
            row = 4
            for so_line in sales_data['data']:
                if so_line.get('serial_no') == 'Total' or so_line.get('product_name'):
                    row += 1
                    sheet.write(row, 0, so_line.get('serial_no', ''),
                                center_bold if so_line.get('serial_no', '') == 'Total' else center)
                    sheet.write(row, 1, so_line.get('zone', ''),
                                center_bold if so_line.get('serial_no', '') == 'Total' else center)
                    sheet.write(row, 2, so_line.get('region', ''),
                                center_bold if so_line.get('serial_no', '') == 'Total' else center)
                    sheet.write(row, 3, so_line.get('asc_name', ''),
                                center_bold if so_line.get('serial_no', '') == 'Total' else center)
                    if detail_type == 'aisp':
                        sheet.write(row, 4, so_line['aisp_name'],
                                    wrap_bold if so_line.get('serial_no', '') == 'Total' else wrap)
                        sheet.write(row, 5, so_line['product_name'],
                                    wrap_bold if so_line.get('serial_no', '') == 'Total' else wrap)
                        sheet.write(row, 6, so_line['product_qty'],
                                    right_align_format_bold if so_line.get('serial_no',
                                                                           '') == 'Total' else right_align_format)
                        sheet.write(row, 7, so_line['total_price'],
                                    right_align_format_bold if so_line.get('serial_no',
                                                                           '') == 'Total' else right_align_format)
                        sheet.write(row, 8, so_line['detail_level'],
                                    wrap_bold if so_line.get('serial_no', '') == 'Total' else wrap)
                    else:
                        sheet.write(row, 4, so_line['product_name'],
                                    wrap_bold if so_line.get('serial_no', '') == 'Total' else wrap)
                        sheet.write(row, 5, so_line['product_qty'],
                                    right_align_format_bold if so_line.get('serial_no',
                                                                           '') == 'Total' else right_align_format)
                        sheet.write(row, 6, so_line['total_price'],
                                    right_align_format_bold if so_line.get('serial_no',
                                                                           '') == 'Total' else right_align_format)
                        sheet.write(row, 7, so_line['detail_level'],
                                    wrap_bold if so_line.get('serial_no', '') == 'Total' else wrap)

            # Adjust column width for the summary
            sheet.set_column('A:A', 15)  # Sl No.
            sheet.set_column('B:B', 15)  # Zone
            sheet.set_column('C:C', 15)  # Region
            sheet.set_column('D:D', 15)  # ASC Name
            if detail_type == 'aisp':
                sheet.set_column('E:E', 30)  # AISP
                sheet.set_column('F:F', 30)  # Product Name
                sheet.set_column('G:G', 15)  # Quantity
                sheet.set_column('H:H', 20)  # Total
                sheet.set_column('H:H', 25)  # Detail Level
            else:
                sheet.set_column('E:E', 30)  # Product Name
                sheet.set_column('F:F', 15)  # Product Qty
                sheet.set_column('G:G', 20)  # Total Price
                sheet.set_column('H:H', 25)  # Detail Level
