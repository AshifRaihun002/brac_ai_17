from odoo import models, fields, api, _
import io
import json
import xlsxwriter
from datetime import datetime
from odoo.tools import date_utils
from odoo.tools.misc import formatLang
import base64
from odoo.http import content_disposition, request


class PurchaseOrderReportWizard(models.TransientModel):
    _name = 'purchase.order.report.wizard'
    _description = 'Purchase Order Report Wizard'

    start_date = fields.Date(string="Start Date", required=True)
    end_date = fields.Date(string="End Date", required=True)
    report_type = fields.Selection([
        ('supply_wise', 'Supply wise'),
        ('item_wise', 'Item Wise'),
        ('pm_wise', 'Procurement Method Wise'),
        ('requisition_wise', 'Requisition Wise'),
        ('category_wise', 'Category Wise')
    ], string='Report Type')
    vendor_ids = fields.Many2many('res.partner', string="Vendor", domain="[('is_vendor', '=', True)]")
    product_ids = fields.Many2many('product.product', string="Product")
    procurement_method = fields.Selection([
        ('quotation_method', 'Quotation Method'),
        ('framework_purchase', 'Framework Purchase'),
        ('direct_purchase', 'Direct Purchase'),
        ('ltm', 'LTM'),
        ('dp-ss', 'DP-SS'),
        ('otm', 'OTM'),
        ],
        string='Procurement Method'
    )
    req_ids = fields.Many2many('brac.purchase.requisition', string="Purchase Requisitions")
    category_ids = fields.Many2many('product.category', string='Category')

    @staticmethod
    def check_tuple_value_for_query(value_list: list):
        """This method take single list value and return tuple value after process
        when select more than one vendor, It will return string value when select one vendor.
        :Example:
        >> (13,14)
        >> '(13)'
        """
        if len(value_list) == 1:
            return f'({value_list[0].id})'
        return tuple([value.id for value in value_list])

    def get_report_query_data(self) -> dict:
        """This method return purchase register dict values based on raw query.

        ``self.vendor_ids`` vendor_id values taken from wizard for filter based on this field.
        ``self.product_id``: product_id values taken from wizard.
        ``self.procurement_method``: procurement_method values taken from wizard.
        ``self.req_ids``: req_ids values taken from wizard.
        ``self.category_ids``: req_ids values taken from wizard.
        """
        self.ensure_one()

        # Define the SQL query with placeholders for filters
        sql_query = """
            SELECT
                company.name AS project_name,
                req.id AS req_id,
                req.name AS req_name,
                req.create_date AS req_date,
                po.name AS po_name,
                po.procurement_method AS name_of_method,
                rfq_line.lot_number AS lot_number,
                po.create_date AS po_issue_date,
                vendor.name AS vendor_name,
                pol.name AS product_name,
                uom.name -> 'en_US' product_uom,
                pol.product_qty AS product_qty,
                pol.price_unit AS unit_price,
                pol.price_subtotal AS subtotal,
                po.date_planned AS delivery_date,
                hr.name AS company_person_name,
                pc.name AS category_name,
                po.state AS state                
            FROM
                purchase_order po
                
            INNER JOIN
                purchase_order_line pol ON po.id = pol.order_id
            INNER JOIN
                brac_purchase_requisition req ON pol.requisition_id = req.id
            INNER JOIN
                request_for_quotation_line rfq_line ON pol.lot_id = rfq_line.id
            INNER JOIN
                res_partner vendor ON po.partner_id = vendor.id
            INNER JOIN 
                res_company company ON po.company_id = company.id
            INNER JOIN
                uom_uom uom ON pol.product_uom = uom.id
            INNER JOIN
                hr_employee hr ON po.company_person_id = hr.id
            INNER JOIN
                product_product pp ON pol.product_id = pp.id
            INNER JOIN 
                product_template pt ON pp.product_tmpl_id = pt.id
            INNER JOIN
                product_category pc ON pt.categ_id = pc.id
            
            WHERE
                    po.state != 'cancel'
                -- filter with date_form and date_to
                AND po.date_order BETWEEN %s AND %s
        """

        # Initialize filter parameters
        params = [self.start_date, self.end_date]

        # Apply additional filters if provided
        if self.vendor_ids:
            sql_query += f" AND po.partner_id IN {self.check_tuple_value_for_query(self.vendor_ids)}"

        if self.product_ids:
            sql_query += f" AND pol.product_id IN {self.check_tuple_value_for_query(self.product_ids)}"

        if self.procurement_method:
            sql_query += f" AND po.procurement_method = '{self.procurement_method}'"

        if self.req_ids:
            sql_query += f" AND req.id IN {self.check_tuple_value_for_query(self.req_ids)}"

        if self.category_ids:
            sql_query += f" AND pc.id IN {self.check_tuple_value_for_query(self.category_ids)}"

        # Execute the SQL query
        self.env.cr.execute(sql_query, tuple(params))
        result = self.env.cr.dictfetchall()

        return result

    @staticmethod
    def prepare_report_dict_data(query_row_data: dict, report_data: list):
        """A function used for prepare data for pdf report table columns,
        It's take two args  `query_row_data` and `report_data`.

        :param dict query_row_data: dictionary holding query row dict data
        :param list report_data: List keep/append in columns value for report
        """
        report_data.append(
            {
                'project_name': query_row_data['project_name'],
                'req_name': query_row_data['req_name'],
                'req_date': query_row_data['req_date'],
                'po_issue_date': query_row_data['po_issue_date'],
                'po_name': query_row_data['po_name'],
                'name_of_method': query_row_data['name_of_method'],
                'lot_number': query_row_data['lot_number'],
                'vendor_name': query_row_data['vendor_name'],
                'product_name': query_row_data['product_name'],
                'product_uom': query_row_data['product_uom'],
                'product_qty': query_row_data['product_qty'],
                'unit_price': query_row_data['unit_price'],
                'subtotal': query_row_data['subtotal'],
                'delivery_date': query_row_data['delivery_date'],
                'company_person_name': query_row_data['company_person_name'],
                'category_name': query_row_data['category_name'],
                'state': query_row_data['state'],
            }
        )

    def process_pdf_report(self):
        """This function used for process query data and send to pdf report."""

        # Get the report data from get_report_query_data method
        query_row_data = self.get_report_query_data()

        # Prepare filter data with default values
        filter_info = {
            'start_date': self.start_date if self.start_date else '',
            'end_date': self.end_date if self.end_date else '',
        }
        if self.vendor_ids:
            vendor_name = [vendor_id.name for vendor_id in self.vendor_ids] if self.vendor_ids else 'All'
            filter_info.update({'vendor_name': vendor_name})

        if self.product_ids:
            product_name = [product_id.name for product_id in self.product_ids] if self.product_ids else 'All'
            filter_info.update({'product_name': product_name})

        if self.procurement_method:
            filter_info.update({'procurement_method': self.procurement_method})

        if self.req_ids:
            req_name = [req_id.name for req_id in self.req_ids] if self.req_ids else 'All'
            filter_info.update({'req_name': req_name})

        if self.category_ids:
            category_name = [category_id.name for category_id in self.category_ids] if self.category_ids else 'All'
            filter_info.update({'category_name': category_name})

        # Prepare the data for the report
        report_dict = {}

        for vendor in filter_info.get('vendor_name', []):
            report_dict.update({f'{vendor}': []})

        for product in filter_info.get('product_name', []):
            report_dict.update({f'{product}': []})

        if filter_info.get('procurement_method'):
            report_dict.update({'procurement_method': []})

        for req_value in filter_info.get('req_name', []):
            report_dict.update({f'{req_value}': []})

        for category_value in filter_info.get('category_name', []):
            report_dict.update({f'{category_value}': []})

        # process and store query row data in report_dict variable
        for line in query_row_data:
            if self.vendor_ids:
                report_data = report_dict.get(line['vendor_name'], [])
            elif filter_info.get('procurement_method'):
                report_data = report_dict.get('procurement_method', [])
            elif self.req_ids:
                report_data = report_dict.get(line['req_name'], [])
            elif self.category_ids:
                report_data = report_dict.get(line['category_name'], [])
            else:
                product_name = line['product_name'].split(']')[1].strip()
                report_data = report_dict.get(product_name, [])

            # Call to process query data and prepare report data
            self.prepare_report_dict_data(line, report_data)

        # context_data for pdf report
        context_data = {
            'vendor_data': report_dict,  # 'docs' is used in Odoo report templates
            'filter_data': filter_info,  # filter information for the report
        }

        # Return the report action, passing the data dictionary to the template
        return self.env.ref('brac_procurement.action_purchase_order_report').report_action(self, data=context_data)

    def generate_xlsx_report(self):
        """This function used for process query data and send to xlsx report."""

        # Get the report data from get_report_query_data method
        query_row_data = self.get_report_query_data()

        # Prepare data to send to the report
        data = {
            'products': query_row_data
        }

        # Generate and return the XLSX file
        return self._generate_xlsx(data)

    def _generate_xlsx(self, data):
        """Generates an XLSX file and returns it as an ir.actions.report action."""
        # Create an in-memory output stream for the XLSX file
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet()

        # Define cell formats
        header_format = workbook.add_format({'bold': True, 'bg_color': '#FFFF99', 'border': 1})
        text_format = workbook.add_format({'border': 1})
        number_format = workbook.add_format({'border': 1, 'num_format': '#,##0.00'})

        # Write headers
        headers = [
            'Project Name', 'Requisition ID', 'Requisition Name', 'Requisition Date', 'PO Name', 'Procurement Method',
            'Lot Number', 'PO Issue Date', 'Vendor Name', 'Product Name', 'Product UOM', 'Product Quantity',
            'Unit Price', 'Subtotal', 'Delivery Date', 'Company Person Name', 'Category Name', 'State'
        ]

        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)

        # Write data rows
        for row, record in enumerate(data['products'], start=1):
            worksheet.write(row, 0, record['project_name'], text_format)
            worksheet.write(row, 1, record['req_id'], text_format)
            worksheet.write(row, 2, record['req_name'], text_format)
            worksheet.write(row, 3, str(record['req_date']), text_format)
            worksheet.write(row, 4, record['po_name'], text_format)
            worksheet.write(row, 5, record['name_of_method'], text_format)
            worksheet.write(row, 6, record['lot_number'], text_format)
            worksheet.write(row, 7, str(record['po_issue_date']), text_format)
            worksheet.write(row, 8, record['vendor_name'], text_format)
            worksheet.write(row, 9, record['product_name'], text_format)
            worksheet.write(row, 10, record['product_uom'], text_format)
            worksheet.write(row, 11, record['product_qty'], number_format)
            worksheet.write(row, 12, record['unit_price'], number_format)
            worksheet.write(row, 13, record['subtotal'], number_format)
            worksheet.write(row, 14, str(record['delivery_date']), text_format)
            worksheet.write(row, 15, record['company_person_name'], text_format)
            worksheet.write(row, 16, record['category_name'], text_format)
            worksheet.write(row, 17, record['state'], text_format)

        # Close the workbook and prepare the binary data
        workbook.close()
        # output.seek(0)

        # Prepare the file for download
        xlsx_data = output.read()
        output.close()

        # Return the file download action as an HTTP response
        return request.make_response(
            xlsx_data,
            headers=[
                ('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                ('Content-Disposition', content_disposition('purchase_order_report.xlsx'))
            ]
        )
