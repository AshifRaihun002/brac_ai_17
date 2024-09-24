from odoo import models, fields, api, _
from odoo import tools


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

    def get_report_data(self) -> dict:
        """This method return purchase register dict values based on raw query

        :param list vendor_ids: vendor_id values taken from wizard.
        :param int product_id: vendor_id values taken from wizard.
        """
        self.ensure_one()

        # Define the SQL query with placeholders for filters
        sql_query = """
            SELECT 
                po.company_id AS project,
                project.name AS project_name,
                req.name AS req_name,
                po.create_date AS order_create_date,
                po.name AS po_name,
                po.procurement_method AS name_of_method,
                rfq_line.lot_number AS lot_number,
                po.date_order AS order_date,
                vendor.name AS vendor_name,
                pol.name AS product_name,
                pol.product_uom AS product_uom,
                uom.name AS product_uom_name,
                
                pol.product_uom_qty AS product_qty,
                pol.price_unit AS unit_price,
                pol.price_subtotal AS subtotal,
                po.date_planned AS delivery_date,
                po.company_person_id AS company_person,
                hr.name AS company_person_name,
                
                rfq.name AS rfq_name,
                po.id AS po_id,
                po.partner_id AS vendor_id,
                pol.product_id AS product_id,
                pol.lot_id AS lot,
                po.rfq_id AS rfq_id,
                rfq_req_rel.brac_purchase_requisition_id AS req_id,
                po.amount_total AS total_amount,
                pc.id AS product_category_id,
                pc.name AS category_name,
                po.state AS state
            FROM 
                purchase_order po
            JOIN 
                request_for_quotation rfq ON po.rfq_id = rfq.id
            LEFT JOIN
                hr_employee hr ON po.company_person_id = hr.id
            LEFT JOIN 
                request_for_quotation_line rfq_line ON rfq.id = rfq_line.rfq_id    
            LEFT JOIN 
                brac_purchase_requisition_request_for_quotation_rel rfq_req_rel 
                ON rfq_req_rel.request_for_quotation_id = rfq.id
            LEFT JOIN 
                brac_purchase_requisition req 
                ON rfq_req_rel.brac_purchase_requisition_id = req.id
            LEFT JOIN 
                res_partner vendor ON po.partner_id = vendor.id
            LEFT JOIN 
                res_company project ON po.company_id = project.id
            LEFT JOIN 
                purchase_order_line pol ON po.id = pol.order_id
            LEFT JOIN
                uom_uom uom ON pol.product_uom = uom.id                        
            LEFT JOIN
                brac_purchase_requisition_line req_line ON rfq_req_rel.brac_purchase_requisition_id = req_line.id
            LEFT JOIN
                product_product pp ON pol.product_id = pp.id
            LEFT JOIN 
                product_template pt ON pp.product_tmpl_id = pt.id
            LEFT JOIN
                product_category pc ON pt.categ_id = pc.id
            WHERE 
                po.state != 'cancel'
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

        sql_query += """
            GROUP BY 
                po.company_id, project.name, req.name, po.create_date, po.name, po.procurement_method, 
                rfq_line.lot_number, po.date_order, vendor.name, pol.name, pol.product_uom, uom.name, 
                pol.product_uom_qty, pol.price_unit, pol.price_subtotal, po.date_planned, po.company_person_id,
                hr.name, rfq.name, po.id, po.partner_id, pol.product_id, pol.lot_id, po.rfq_id,
                rfq_req_rel.brac_purchase_requisition_id, po.amount_total,pc.id, pc.name, po.state
        """

        # Execute the SQL query
        self.env.cr.execute(sql_query, tuple(params))
        result = self.env.cr.dictfetchall()

        return result

    def process_report(self):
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

        # Get the report data from get_report_data method
        query_row_data = self.get_report_data()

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

        # process query filtered data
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

        # Final data dictionary
        context_data = {
            'vendor_data': report_dict,  # 'docs' is used in Odoo report templates
            'filter_data': filter_info,  # filter information for the report
        }

        # Return the report action, passing the data dictionary to the template
        return self.env.ref('brac_procurement.action_purchase_order_report').report_action(self, data=context_data)

    @staticmethod
    def prepare_report_dict_data(query_row_data: dict, report_data: list):
        """A function used for prepare data for report table columns,
        It's take two args  `query_row_data` and `report_data`.

        :param dict query_row_data: dictionary holding query row dict data
        :param list report_data: List keep/append in columns value for report
        """
        report_data.append(
            {
                'project': query_row_data['project'],
                'project_name': query_row_data['project_name'],
                'req_name': query_row_data['req_name'],
                'order_create_date': query_row_data['order_create_date'],
                'order_date': query_row_data['order_date'],
                'po_name': query_row_data['po_name'],
                'name_of_method': query_row_data['name_of_method'],
                'lot_number': query_row_data['lot_number'],
                'vendor_name': query_row_data['vendor_name'],
                'product_name': query_row_data['product_name'],
                'product_uom': query_row_data['product_uom'],
                'product_uom_name': query_row_data['product_uom_name'],
                'product_qty': query_row_data['product_qty'],
                'unit_price': query_row_data['unit_price'],
                'subtotal': query_row_data['subtotal'],
                'delivery_date': query_row_data['delivery_date'],
                'company_person': query_row_data['company_person'],
                'company_person_name': query_row_data['company_person_name'],
                'rfq_name': query_row_data['rfq_name'],
                'po_id': query_row_data['po_id'],
                'vendor_id': query_row_data['vendor_id'],
                'product_id': query_row_data['product_id'],
                'lot': query_row_data['lot'],
                'rfq_id': query_row_data['rfq_id'],
                'req_id': query_row_data['req_id'],
                'total_amount': query_row_data['total_amount'],
                'product_category_id': query_row_data['product_category_id'],
                'category_name': query_row_data['category_name'],
                'state': query_row_data['state'],
            }
        )
