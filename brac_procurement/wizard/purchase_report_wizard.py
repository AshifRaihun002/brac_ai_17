from odoo import models, fields, api, _
from odoo import tools


class PurchaseOrderReportWizard(models.TransientModel):
    _name = 'purchase.order.report.wizard'
    _description = 'Purchase Order Report Wizard'

    start_date = fields.Date(string="Start Date", required=True)
    end_date = fields.Date(string="End Date", required=True)
    report_type = fields.Selection([
        ('supply_wise', 'Supply wise'), ('po_wise', 'PO Wise'), ('item_wise', 'Item Wise'),
        ('pm_wise', 'Procurement Method Wise'), ('requisition_wise', 'Requisition Wise'),
        ('category_wise', 'Category Wise')
    ], string='Report Type')
    vendor_ids = fields.Many2many('res.partner', string="Vendor", domain="[('supplier_rank', '>', 0)]")
    product_id = fields.Many2one('product.product', string="Product")

    def check_tuple_value_for_query(self):
        if len(self.vendor_ids) == 1:
            return f'({self.vendor_ids[0].id})'
        return tuple([vendor.id for vendor in self.vendor_ids])

    def get_report_data(self):
        self.ensure_one()

        # Define the SQL query with placeholders for filters
        sql_query = """
            SELECT 
                po.company_id AS project,
                project.name AS project_name,
                po.id AS po_id,
                po.name AS po_name,
                po.procurement_method AS name_of_method,
                po.partner_id AS vendor_id,
                vendor.name AS vendor_name,
                pol.product_id AS product_id,
                pol.lot_id AS lot,
                rfq_line.lot_number AS lot_number,
                pol.name AS product_name,
                po.rfq_id AS rfq_id,
                rfq_req_rel.brac_purchase_requisition_id AS req_id,
                req.name AS req_name,
                po.amount_total AS total_amount,
                po.date_order AS order_date,
                rfq.name AS rfq_name
            FROM 
                purchase_order po
            JOIN 
                request_for_quotation rfq ON po.rfq_id = rfq.id
            LEFT JOIN 
                request_for_quotation_line rfq_line ON rfq.id = rfq_line.rfq_id  -- Join to get the lot_number    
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
            WHERE 
                po.state != 'cancel'
                AND po.date_order BETWEEN %s AND %s
        """

        # Initialize filter parameters
        params = [self.start_date, self.end_date]

        # Apply additional filters if provided
        if self.vendor_ids:
            sql_query += f" AND po.partner_id IN {self.check_tuple_value_for_query()}"

        if self.product_id:
            sql_query += " AND pol.product_id = %s"
            params.append(self.product_id.id)

        sql_query += """
            GROUP BY 
                po.id, project.name, vendor.name, pol.product_id, pol.name, name_of_method, lot,
                rfq_req_rel.brac_purchase_requisition_id, rfq_line.lot_number, req.name, rfq.name
        """

        # Execute the SQL query
        self.env.cr.execute(sql_query, tuple(params))
        result = self.env.cr.dictfetchall()

        return result

    def process_report(self):
        # Prepare filter data with default values
        filter_info = {
            'vendor_name': [vendor_id.name for vendor_id in self.vendor_ids] if self.vendor_ids else 'All',  # Default to 'All' if no vendor is selected
            'product_name': self.product_id.name if self.product_id else 'All',  # Default to 'All' if no product is selected
            'start_date': self.start_date if self.start_date else '',
            'end_date': self.end_date if self.end_date else '',
        }

        # Get the report data from get_report_data method
        report_data = self.get_report_data()
        # Prepare the data for the report
        report_list = []
        for line in report_data:

            report_list.append({
                'project_name': line['project_name'],
                'po_name': line['po_name'],
                'vendor_name': line['vendor_name'],
                'product_name': line['product_name'],
                'req_name': line['req_name'],
                'rfq_name': line['rfq_name'],
                'name_of_method': line['name_of_method'],
                'lot': line['lot'],
                'lot_number': line['lot_number'],
                'total_amount': line['total_amount'],
                'order_date': line['order_date'],
            })

        # Final data dictionary
        data = {
            'form_data': report_list,
            'report_data': report_list,  # 'docs' is used in Odoo report templates
            'filter_data': filter_info,  # filter information for the report
        }

        # Return the report action, passing the data dictionary to the template
        return self.env.ref('brac_procurement.action_purchase_order_report').report_action(self, data=data)
