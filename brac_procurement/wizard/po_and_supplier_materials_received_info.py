# -*- coding: utf-8 -*-
import io
import base64
import xlsxwriter
from collections import defaultdict
from datetime import datetime

from odoo import models, fields, api, _


class PoAndSupplierMaterialsReceivedInfo(models.TransientModel):
    _name = 'po.and.supplier.materials.received.info.wizard'
    _description = 'PO and Supplier Materials Received Information'

    start_date = fields.Date(string="Start Date", required=True)
    end_date = fields.Date(string="End Date", required=True)

    def prepare_po_supplier_materials_received_query_data(self):
        """This method return `PO and Supplier Materials Received Information` listdict values based on raw query."""
        self.ensure_one()

        # Define the SQL query with placeholders for filters
        sql_query = f"""
            WITH picking_summary AS (
                SELECT 
                    po.id AS purchase_order_id,
                    po.name AS purchase_order_name,
                    po.date_order AS order_date, -- Include date_order from purchase_order
                    pol.id AS purchase_order_line_id,
                    pol.product_id,
                    pp.default_code AS product_code,
                    pt.name->>'en_US' AS product_name,
                    pol.product_qty AS ordered_quantity,
                    pol.price_unit AS price_unit, -- Include price_unit from purchase_order_line
                    sm.id AS stock_move_id,
                    sm.picking_id AS picking_id,
                    sp.name AS picking_name,
                    sp.scheduled_date AS picking_scheduled_date, -- Include scheduled_date from stock_picking
                    sp.state AS picking_state,
                    sml.id AS stock_move_line_id, -- Include stock_move_line_id
                    COALESCE(SUM(sml.quantity), 0) AS done_quantity -- Sum of done quantities
                FROM 
                    purchase_order_line pol
                JOIN 
                    purchase_order po ON pol.order_id = po.id
                LEFT JOIN 
                    stock_move sm ON sm.purchase_line_id = pol.id
                LEFT JOIN 
                    stock_picking sp ON sp.id = sm.picking_id
                LEFT JOIN 
                    stock_move_line sml ON sml.move_id = sm.id
                LEFT JOIN 
                    product_product pp ON pp.id = pol.product_id
                LEFT JOIN 
                    product_template pt ON pt.id = pp.product_tmpl_id
                WHERE 
                    po.state NOT IN ('cancel') -- Exclude cancelled purchase orders
                    AND sp.state NOT IN ('cancel') -- Exclude cancelled pickings
                    AND sp.state = 'done' -- Only include completed pickings
                    AND po.date_order BETWEEN %s AND %s
                GROUP BY 
                    po.id, po.name, po.date_order, pol.id, pol.product_id, pp.default_code, pt.name, 
                    pol.product_qty, pol.price_unit, sm.id, sm.picking_id, sp.name, sp.scheduled_date, 
                    sp.state, sml.id -- Include scheduled_date and stock_move_line_id in GROUP BY
            )
            SELECT 
                ps.purchase_order_id,
                ps.purchase_order_name,
                ps.order_date, -- Include date_order in final SELECT
                ps.purchase_order_line_id,
                ps.product_id,
                ps.product_code,
                ps.product_name,
                ps.ordered_quantity,
                ps.price_unit,
                ps.done_quantity,
                ps.ordered_quantity - ps.done_quantity AS pending_quantity, -- Calculate Pending Quantity
                ps.ordered_quantity * ps.price_unit AS stock_value, -- Calculate Stock Value
                ps.picking_id, -- Include picking_id
                ps.picking_scheduled_date, -- Include scheduled_date in final SELECT
                ps.stock_move_line_id, -- Include stock_move_line_id
                COUNT(DISTINCT ps.picking_id) AS pickings_created -- Count of distinct pickings
            FROM 
                picking_summary ps
            GROUP BY 
                ps.purchase_order_id, ps.purchase_order_name, ps.order_date, ps.purchase_order_line_id, 
                ps.product_id, ps.product_code, ps.product_name, ps.ordered_quantity, ps.price_unit, 
                ps.done_quantity, ps.picking_id, ps.picking_scheduled_date, ps.stock_move_line_id -- Add scheduled_date to GROUP BY
            ORDER BY 
                ps.purchase_order_id, ps.purchase_order_line_id;	
        """

        # Initialize filter parameters
        params = [self.start_date.strftime('%Y-%m-%d'), self.end_date.strftime('%Y-%m-%d')]

        # Execute the SQL query
        self.env.cr.execute(sql_query, tuple(params))
        result = self.env.cr.dictfetchall()

        # If no results found and only date range is provided, ensure proper handling
        if not result:
            return []  # Return an empty list or appropriate value if no results found

        return result

    @staticmethod
    def prepare_header_for_po_supplier_materials(final_result, picking_count, sheet, workbook):
        # Define formats for header and numbers
        header_format = workbook.add_format(
            {
                'bold': True,
                'bg_color': '#FFC000',
                'text_wrap': True,
                'align': 'center',
                'valign': 'vcenter',
                'border': 1,
                'border_color': 'black'
            }
        )
        sub_header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#bbe33d',
            'border': 1,
            'border_color': 'black'
        })

        # Main header
        sheet.merge_range(0, 6, 0, 10, 'BRAC Bull Station', header_format)
        sheet.merge_range(1, 6, 1, 10, 'Shambhugonj,Mymensingh', header_format)
        # Set Row Height
        sheet.set_row(0, 25)
        sheet.set_row(1, 25)

        """Prepare sub header"""
        sheet.merge_range(3, 0, 4, 0, 'SL.No.', sub_header_format)
        sheet.merge_range(3, 1, 4, 1, 'Name of Items', sub_header_format)
        # Set Column Width
        sheet.set_column(1, 1, len('Name of Items') + 10, None)

        # title for As per P.O
        sheet.merge_range(3, 2, 3, 5, 'As per P.O', sub_header_format)
        sheet.write(4, 2, 'Date', sub_header_format)
        sheet.set_column(2, 2, 15)
        sheet.write(4, 3, 'Quantity', sub_header_format)
        sheet.set_column(3, 3, 15)
        sheet.write(4, 4, 'Rate', sub_header_format)
        sheet.set_column(4, 4, 15)
        sheet.write(4, 5, 'Amount', sub_header_format)
        sheet.set_column(5, 5, 15)

        # title for challans
        sheet.merge_range(3, 6, 3, picking_count * 2 + 5, 'Received as per Challan', sub_header_format)

        start_challan_column = 6
        for _ in range(picking_count):
            sheet.write(4, start_challan_column, 'Date', sub_header_format)
            sheet.set_column(start_challan_column, start_challan_column, 15)
            sheet.write(4, start_challan_column + 1, 'Quantity', sub_header_format)
            sheet.set_column(start_challan_column + 1, start_challan_column + 1, 15)
            start_challan_column += 2

        # Add Total Received and Remaining Balance columns
        sheet.merge_range(3, start_challan_column, 4, start_challan_column, 'Total Received', sub_header_format)
        sheet.set_column(start_challan_column, start_challan_column, 15)
        sheet.merge_range(3, start_challan_column + 1, 4, start_challan_column + 1, 'Remaining Balance', sub_header_format)
        sheet.set_column(start_challan_column + 1, start_challan_column + 1, 25)
        """End Prepare sub header"""

    def _format_po_supplier_materials_received_xls(self, data, picking_count, sheet, workbook):
        """This script generates an Excel report for PO and Supplier Materials Received Info."""
        sub_header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#bbe33d',
            'border': 1,
            'border_color': 'black'
        })
        number_format = workbook.add_format({
            'num_format': '#,##0.00',
            'border': 1,
            'border_color': 'black'
        })
        row_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'border_color': 'black'
        })

        # Call this function for sheet header prepare
        self.prepare_header_for_po_supplier_materials(data, picking_count, sheet, workbook)

        """ Write row data """
        row = 5  # Start writing rows from this row (below headers)

        for po_name, po_data in data.items():
            col = 0  # Start writing from the first column

            # SL.No.
            sheet.write(row, col, row - 4, sub_header_format)  # Row number as SL.No.

            # Heads of Expenditure (Product Name)
            sheet.write(row, col + 1, po_data['product_name'], None)

            # As per P.O - Date, Quantity, Rate, Amount
            sheet.write(row, col + 2, po_data['order_date'].strftime('%Y-%m-%d'), None)
            sheet.write(row, col + 3, po_data['ordered_quantity'], number_format)
            sheet.write(row, col + 4, po_data['price_unit'], number_format)
            sheet.write(row, col + 5, po_data['stock_amount'], number_format)

            # Received as per Challan - Date, Quantity
            start_challan_column = 6
            for picking in po_data['pickings']:
                sheet.write(row, start_challan_column, picking['picking_scheduled_date'].strftime('%Y-%m-%d'), None)
                sheet.write(row, start_challan_column + 1, picking['done_quantity'], number_format)
                start_challan_column += 2

            remaining_quantity = po_data['remaining_quantity']
            total_done_quantity = po_data['total_done_quantity']

            last_tow_row = (picking_count*2) + 6
            # Write the "Total Received" and "Remaining Balance"
            sheet.write(row, last_tow_row, total_done_quantity, row_format)  # Total Received
            sheet.write(row, last_tow_row + 1, remaining_quantity, row_format)  # Remaining Balance

            # Move to the next row
            row += 1
        """ Write row data """

    @staticmethod
    def prepare_table_data_for_xlsx_sheet(data):
        # Prepare the result dictionary
        result = defaultdict(lambda: {
            'product_name': None,
            'order_date': None,
            'ordered_quantity': 0,
            'price_unit': 0,
            'stock_amount': 0,
            'total_done_quantity': 0,  # Sum of done_quantity
            'remaining_quantity': 0,  # Remaining quantity = ordered_quantity - total_done_quantity
            'max_pickings': 0,  # Total count of pickings
            'pickings': []
        })

        for record in data:
            po_name = record['purchase_order_name']

            if not result[po_name]['product_name']:
                result[po_name]['product_name'] = record['product_name']
                result[po_name]['order_date'] = record['order_date']
                result[po_name]['ordered_quantity'] = record['ordered_quantity']
                result[po_name]['price_unit'] = record['price_unit']
                result[po_name]['stock_amount'] = record['stock_value']

            # Add picking details
            result[po_name]['pickings'].append({
                'picking_scheduled_date': record['picking_scheduled_date'],
                'done_quantity': record['done_quantity']
            })

            # Add to total done_quantity
            result[po_name]['total_done_quantity'] += record['done_quantity']

        # Calculate remaining_quantity and max_pickings for each purchase order
        for po_name, po_data in result.items():
            po_data['remaining_quantity'] = po_data['ordered_quantity'] - po_data['total_done_quantity']
            po_data['max_pickings'] = len(po_data['pickings'])

        # Convert defaultdict to a regular dictionary
        final_result = dict(result)

        # Calculate the maximum value of max_pickings
        max_pickings_count = max(po_data['max_pickings'] for po_data in final_result.values())

        return final_result, max_pickings_count

    def generate_po_supplier_materials_received_report(self):
        """This function encapsulates the entire process of generating a CapEx budget report in Excel format,
        formatting it, saving/downloading the report.
        """
        # get the data from the query
        data = self.prepare_po_supplier_materials_received_query_data()

        # Process the data to prepare the sheet data
        sheet_data, max_pickings_count = self.prepare_table_data_for_xlsx_sheet(data)

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        # Add Work Sheet with name
        sheet = workbook.add_worksheet('PO and Supplier Materials Received Info Report')

        # Prepare XLSX sheet
        self._format_po_supplier_materials_received_xls(sheet_data, max_pickings_count, sheet, workbook)

        workbook.close()
        output.seek(0)
        output.read()
        attachment_id = self.env['ir.attachment'].create({
            'name': f"PO and Supplier Materials Received Information Report - {_('XLSX report')}",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }
