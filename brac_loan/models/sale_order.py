from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    aisp_loan_id = fields.Many2one('aisp.loan', string='Loan No.')

    loan_id = fields.Many2one('aisp.loan', string='Loan No.')
    loan_amount = fields.Float(string='Loan Amount', related='loan_id.loan_amount')
    advance_amount = fields.Float(string='Advance Amount', related='loan_id.advance_deposit')
    installment_qty = fields.Integer(string='No. of Installment', related='loan_id.installment_qty')
    installment_start_date = fields.Date(string='Installment Start Date', related='loan_id.date')
    installment_line_ids = fields.One2many('aisp.installment', compute='_compute_installment_line_ids', string='Installments')

    @api.onchange('requisition_id', 'partner_id')
    def _onchange_sales_requisition_id(self):
        super()._onchange_sales_requisition_id()
        for rec in self:
            if rec.requisition_id:
                rec.payment_type = rec.requisition_id.payment_type

                rec.loan_id = rec.requisition_id.loan_id
            else:
                rec.payment_type = 'none'
                rec.loan_id = None

    @api.depends('loan_id')
    def _compute_installment_line_ids(self):
        for rec in self:
            rec.installment_line_ids = rec.loan_id.installment_line_ids


