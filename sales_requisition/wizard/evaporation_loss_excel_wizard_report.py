# -*- coding: utf-8 -*-
import xlsxwriter
from odoo import models


class EvaporationLossReportXlsx(models.AbstractModel):
    _name = 'report.sales_requisition.evaporation_loss_report_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, docs):
        report_data = docs[0].action_new_fetch_data()
        company = docs[0].company_id

        # Formatting styles
        header_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'bold': True,
            'bg_color': '#FFC000', 'border': 1, 'text_wrap': True
        })
        center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        percent_format = workbook.add_format({'num_format': '0.00%', 'border': 1})

        # Evaporation Loss Report (Warehouse Data)
        # if docs[0].report_type == 'supply_chain':
        #     worksheet = workbook.add_worksheet("Evaporation Loss (Warehouse)")
        #
        #     # Title and company info
        #     worksheet.merge_range(0, 0, 0, 4, company.name, header_format)
        #     worksheet.merge_range(1, 0, 1, 4, f"{company.street}", header_format)
        #     worksheet.merge_range(2, 0, 2, 4, "Evaporation Loss Report (Warehouse)", header_format)
        #     worksheet.write(3, 0, f"From: {docs[0].from_date}", bold_format)
        #     worksheet.write(3, 4, f"To: {docs[0].to_date}", bold_format)
        #
        #     # Table headers
        #     headers = ["ASC Name", "Distribution", "Received", "Loss", "Loss (%)"]
        #     for col_num, header in enumerate(headers):
        #         worksheet.write(5, col_num, header, header_format)
        #
        #     # Data rows
        #     row = 6
        #     total_distribution = total_received = total_loss = 0
        #     for wh_name, values in report_data.get('data', {}).items():
        #         worksheet.write(row, 0, wh_name, center_format)
        #         worksheet.write(row, 1, values.get('Distribution', 0), center_format)
        #         worksheet.write(row, 2, values.get('Received', 0), center_format)
        #         worksheet.write(row, 3, values.get('Loss', 0), center_format)
        #         worksheet.write(row, 4, values.get('Loss(%)', 0) / 100, percent_format)
        #
        #         # Summing totals
        #         total_distribution += values.get('Distribution', 0)
        #         total_received += values.get('Received', 0)
        #         total_loss += values.get('Loss', 0)
        #
        #         row += 1
        #
        #     # Write totals
        #     worksheet.write(row, 0, "Total", bold_format)
        #     worksheet.write(row, 1, total_distribution, bold_format)
        #     worksheet.write(row, 2, total_received, bold_format)
        #     worksheet.write(row, 3, total_loss, bold_format)
        #     worksheet.write(row, 4, "", bold_format)
        #
        #     # Set column widths
        #     worksheet.set_column(0, 0, 20)
        #     worksheet.set_column(1, 4, 15)
        #
        # # Evaporation Loss Report (Overall ASC Data)
        # if docs[0].report_type == 'sales':
        worksheet = workbook.add_worksheet("Evaporation Loss (Overall)")

        # Title and company info
        worksheet.merge_range(0, 0, 0, 8, company.name, header_format)
        worksheet.merge_range(1, 0, 1, 8, f"{company.street}", header_format)
        worksheet.merge_range(2, 0, 2, 8, "Evaporation Loss Report (Overall)", header_format)
        worksheet.write(3, 0, f"From: {docs[0].from_date}", bold_format)
        worksheet.write(3, 8, f"To: {docs[0].to_date}", bold_format)

        # Table headers
        headers = [
            "ASC Name", "Opening Stock", "Total Received", "Manually Received",
            "Total Consumption", "Delivery", "Total Loss", "Closing Balance",
            "Evaporation Loss (%)"
        ]
        for col_num, header in enumerate(headers):
            worksheet.write(5, col_num, header, header_format)

        worksheet.set_row(5, 30)
        # Data rows
        row = 6
        total_opening_stock = total_received = total_manually_received = total_consumption = total_loss = total_delivery = total_closing_balance = 0
        for asc_name, values in report_data.get('data', {}).items():
            worksheet.write(row, 0, asc_name, center_format)
            worksheet.write(row, 1, values.get('opening_stock', 0), center_format)
            worksheet.write(row, 2, values.get('total_received', 0), center_format)
            worksheet.write(row, 3, values.get('total_ln2_received_without_dist', 0), center_format)
            worksheet.write(row, 4, values.get('total_consumption', 0), center_format)
            worksheet.write(row, 5, values.get('delivery', 0), center_format)
            worksheet.write(row, 6, values.get('total_loss', 0), center_format)
            worksheet.write(row, 7, values.get('Balance', 0), center_format)
            worksheet.write(row, 8, values.get('loss_percentage', 0) / 100, percent_format)

            # Summing totals
            total_opening_stock += values.get('opening_stock', 0)
            total_received += values.get('total_received', 0)
            total_manually_received += values.get('total_ln2_received_without_dist', 0)
            total_consumption += values.get('total_consumption', 0)
            total_loss += values.get('total_loss', 0)
            total_delivery += values.get('delivery', 0)
            total_closing_balance += values.get('Balance', 0)

            row += 1

            # Write totals
            worksheet.write(row, 0, "Total", bold_format)
            worksheet.write(row, 1, total_opening_stock, bold_format)
            worksheet.write(row, 2, total_received, bold_format)
            worksheet.write(row, 3, total_manually_received, bold_format)
            worksheet.write(row, 4, total_consumption, bold_format)
            worksheet.write(row, 5, total_delivery, bold_format)
            worksheet.write(row, 6, total_loss, bold_format)
            worksheet.write(row, 7, total_closing_balance, bold_format)
            worksheet.write(row, 8, "", bold_format)

            # Set column widths
            worksheet.set_column(0, 0, 20)
            worksheet.set_column(1, 8, 15)

        # if docs[0].report_type == 'vie':
        #     doc = docs[0]
        #     company = doc.company_id
        #     report_data = doc.action_new_fetch_data().get("data", [])
        #
        #     # Formatting styles
        #     header_format = workbook.add_format({
        #         'align': 'center', 'valign': 'vcenter', 'bold': True,
        #         'bg_color': '#FFC000', 'border': 1, 'text_wrap': True
        #     })
        #     center_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        #     bold_format = workbook.add_format({'bold': True, 'border': 1})
        #     bold_format_right = workbook.add_format({'bold': True, 'align': 'right', 'border': 1})
        #     percent_format = workbook.add_format({'num_format': '0.00%', 'border': 1})
        #
        #     worksheet = workbook.add_worksheet("Evaporation Loss (VIE)")
        #
        #     # Title and Company Info
        #     worksheet.merge_range(0, 0, 0, 7, company.name, header_format)
        #     worksheet.merge_range(1, 0, 1, 7, f"{company.street}", header_format)
        #     worksheet.merge_range(2, 0, 2, 7, "Evaporation Loss Report (VIE)", header_format)
        #     worksheet.write(3, 0, f"From: {doc.from_date}", bold_format)
        #     worksheet.write(3, 7, f"To: {doc.to_date}", bold_format)
        #
        #     # Table headers
        #     headers = [
        #         "Warehouse", "Opening Balance", "Received",
        #         "Distributed to Labs", "Distributed to ASC",
        #         "Closing Balance", "Evaporation Loss", "Loss (%)"
        #     ]
        #     for col_num, header in enumerate(headers):
        #         worksheet.write(5, col_num, header, header_format)
        #
        #     # Data rows
        #     row = 6
        #     total_opening = total_received = total_lab_dist = 0
        #     total_asc_dist = total_closing = total_loss = 0
        #
        #     for record in report_data:
        #         worksheet.write(row, 0, record.get("location_name", ""), center_format)
        #         worksheet.write(row, 1, record.get("opening_balance", 0), center_format)
        #         worksheet.write(row, 2, record.get("received", 0), center_format)
        #         worksheet.write(row, 3, record.get("lab_distributed", 0), center_format)
        #         worksheet.write(row, 4, record.get("asc_distributed", 0), center_format)
        #         worksheet.write(row, 5, record.get("closing_balance", 0), center_format)
        #         worksheet.write(row, 6, record.get("ev_loss", 0), center_format)
        #         worksheet.write(row, 7, record.get("loss(%)", 0) / 100, percent_format)
        #
        #         # Summing totals
        #         total_opening += record.get("opening_balance", 0)
        #         total_received += record.get("received", 0)
        #         total_lab_dist += record.get("lab_distributed", 0)
        #         total_asc_dist += record.get("asc_distributed", 0)
        #         total_closing += record.get("closing_balance", 0)
        #         total_loss += record.get("ev_loss", 0)
        #
        #         row += 1
        #
        #     # Totals Row
        #     worksheet.write(row, 0, "Total", bold_format_right)
        #     worksheet.write(row, 1, total_opening, bold_format)
        #     worksheet.write(row, 2, total_received, bold_format)
        #     worksheet.write(row, 3, total_lab_dist, bold_format)
        #     worksheet.write(row, 4, total_asc_dist, bold_format)
        #     worksheet.write(row, 5, total_closing, bold_format)
        #     worksheet.write(row, 6, total_loss, bold_format)
        #     worksheet.write(row, 7, "", bold_format)  # No total for percentage
        #
        #     worksheet.set_row(5, 30)
        #     # Set column widths
        #     worksheet.set_column(0, 0, 20)  # Warehouse column
        #     worksheet.set_column(1, 6, 13)  # Numeric columns
        #     worksheet.set_column(7, 7, 15)  # Percentage column
