from odoo import models
from datetime import datetime
import io
import xlsxwriter


class RoadmapWiseReportXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.report_distribution_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        report_data = docs[0]._get_new_detailed_report_data()
        company = self.env.user.company_id

        header_format = workbook.add_format({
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

        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        center_format_wrapped = workbook.add_format(
            {'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': 'cyan', 'text_wrap': True})
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#b5d9ef'})
        roadmap_number_format = workbook.add_format({'border': 1, 'align': 'right', 'bg_color': '#85e3ff'})

        worksheet = workbook.add_worksheet("Roadmap Report")

        worksheet.merge_range(0, 0, 0, 10, company.name, header_format)
        worksheet.merge_range(1, 0, 1, 10, f"{company.street}", company_address_format)
        worksheet.merge_range(2, 0, 2, 10, "Semen Stock Report", report_format)
        worksheet.write(3, 0, f"From: {docs[0].start_date}", bold_format)
        worksheet.write(3, 10, f"To: {docs[0].end_date}", bold_format)
        headers = [
            "Breed", "Bull", "Opening Stock", "Received from Lab", "Receive from Other Bull Station",
            "Total Adjustment", "Distributed to ASC/DA", "Distributed to Other Bull Station", "QC Check",
            "NCP", "Closing Stock"
        ]
        # for col_num, header in enumerate(headers):
        #     worksheet.write(5, col_num, header, header_format)
        row = 5
        for roadmap, breeds in report_data.items():

            worksheet.merge_range(row, 2, row, 4, f'Roadmap: {roadmap}', center_format_wrapped)
            row += 1
            for col_num, header in enumerate(headers):
                worksheet.write(row, col_num, header, header_format)
                worksheet.set_row(row, 25)
            row += 1

            roadmap_totals = {
                'opening_stock': 0,
                'received_from_lab': 0,
                'receive_from_other_bull_station': 0,
                'total_adjustment': 0,
                'distribute_to_da': 0,
                'distribute_to_other': 0,
                'qc_check': 0,
                'ncp': 0,
                'closing_stock': 0,
            }

            for breed, bulls in breeds.items():
                group_count = 0
                for bull, details in bulls.items():
                    if str(bull).strip().lower() == "total":
                        worksheet.write(row, 0, breed, number_format)
                        worksheet.write(row, 1, bull, number_format)
                        worksheet.write(row, 2, details.get('opening_stock', 0), number_format)
                        worksheet.write(row, 3, details.get('received_from_lab', 0), number_format)
                        worksheet.write(row, 4, details.get('receive_from_other_bull_station', 0), number_format)
                        worksheet.write(row, 5, details.get('total_adjustment', 0), number_format)
                        worksheet.write(row, 6, details.get('distribute_to_da', 0), number_format)
                        worksheet.write(row, 7, details.get('distribute_to_other', 0), number_format)
                        worksheet.write(row, 8, details.get('qc_check', 0), number_format)
                        worksheet.write(row, 9, details.get('ncp', 0), number_format)
                        worksheet.write(row, 10, details.get('closing_stock', 0), number_format)
                        row += 1
                        continue

                    for key in roadmap_totals:
                        roadmap_totals[key] += details.get(key, 0)

                    if group_count == 0:
                        worksheet.write(row, 0, breed, center_format)
                    else:
                        # worksheet.merge_range(row-1, 0, row-1 + group_count, 0, breed, center_format)
                        worksheet.merge_range(row-1, 0, row-1 + 1, 0, breed, center_format)
                    group_count += 1
                    worksheet.write(row, 0, breed, center_format)
                    worksheet.write(row, 1, bull, center_format)
                    worksheet.write(row, 2, details.get('opening_stock', 0), number_format)
                    worksheet.write(row, 3, details.get('received_from_lab', 0), number_format)
                    worksheet.write(row, 4, details.get('receive_from_other_bull_station', 0), number_format)
                    worksheet.write(row, 5, details.get('total_adjustment', 0), number_format)
                    worksheet.write(row, 6, details.get('distribute_to_da', 0), number_format)
                    worksheet.write(row, 7, details.get('distribute_to_other', 0), number_format)
                    worksheet.write(row, 8, details.get('qc_check', 0), number_format)
                    worksheet.write(row, 9, details.get('ncp', 0), number_format)
                    worksheet.write(row, 10, details.get('closing_stock', 0), number_format)
                    row += 1

            worksheet.write(row, 0, 'Roadmap Total', roadmap_number_format)
            worksheet.write(row, 1, '', roadmap_number_format)
            worksheet.write(row, 2, roadmap_totals['opening_stock'], roadmap_number_format)
            worksheet.write(row, 3, roadmap_totals['received_from_lab'], roadmap_number_format)
            worksheet.write(row, 4, roadmap_totals['receive_from_other_bull_station'], roadmap_number_format)
            worksheet.write(row, 5, roadmap_totals['total_adjustment'], roadmap_number_format)
            worksheet.write(row, 6, roadmap_totals['distribute_to_da'], roadmap_number_format)
            worksheet.write(row, 7, roadmap_totals['distribute_to_other'], roadmap_number_format)
            worksheet.write(row, 8, roadmap_totals['qc_check'], roadmap_number_format)
            worksheet.write(row, 9, roadmap_totals['ncp'], roadmap_number_format)
            worksheet.write(row, 10, roadmap_totals['closing_stock'], roadmap_number_format)
            worksheet.set_row(row, 24)
            row += 1

        worksheet.set_row(5, 25)
        for row_size_id in range(8, row + 1):
            worksheet.set_row(row_size_id, 22)
