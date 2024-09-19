from odoo import api, models, fields, _
from typing import Any


class PurchaseRegister(models.Model):
    _name = 'purchase.register'
    _description = 'Purchase Register'

    date_from = fields.Date(string='Date From', required=True)
    date_to = fields.Date(string='Date To', required=True)
    vendor_id = fields.Many2one(comodel_name='res.partner', string='Vendor')

    def print_purchase_register_report(self) -> Any:
        """
        A function which is used for print report or excel report based on wizard fields input value.
        """
        self.env.cr.execute(
            """
            SELECT 
                po.company_id AS project,
                project.name AS project_name,
                po.id AS po_id,
                po.name AS po_name,
                po.partner_id AS vendor_id,
                vendor.name AS vendor_name,  -- Join to get vendor name
                pol.product_id AS product_id,  -- Join to get product data
                pol.name AS product_name,
                po.rfq_id AS rfq_id,
                rfq_req_rel.brac_purchase_requisition_id AS req_id,  -- Many2many relation
                req.name AS req_name,  -- Join to get the requisition name
                po.amount_total AS total_amount,
                po.date_order AS order_date,
                rfq.name AS rfq_name
            FROM 
                purchase_order po
            JOIN 
                request_for_quotation rfq ON po.rfq_id = rfq.id
            LEFT JOIN 
                brac_purchase_requisition_request_for_quotation_rel rfq_req_rel 
                ON rfq_req_rel.request_for_quotation_id = rfq.id  -- Many2many relation table
            LEFT JOIN
                brac_purchase_requisition req 
                ON rfq_req_rel.brac_purchase_requisition_id = req.id  -- Join to get requisition data
            LEFT JOIN 
                res_partner vendor ON po.partner_id = vendor.id  -- Join to get vendor data
            LEFT JOIN 
                res_company project ON po.company_id = project.id  -- Join to get vendor data	
            LEFT JOIN 
                purchase_order_line pol ON po.id = pol.order_id  -- Join to get order line data
            WHERE 
                po.state != 'cancel'
            GROUP BY 
                po.id,project.name,vendor.name,pol.product_id,pol.name,rfq_req_rel.brac_purchase_requisition_id,
                req.name,rfq_name;
            """
        )
        results = self.env.cr.dictfetchall()
        context = {
            'data': results,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'vendor_id': self.vendor_id.name
        }
        # Call the report action and pass the context
        return self.env.ref(
            'brac_procurement.action_purchase_register_report_template'
        ).sudo().report_action(self, data=context)
