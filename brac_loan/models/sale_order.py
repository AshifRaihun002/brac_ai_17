from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    aisp_loan_id = fields.Many2one('aisp.loan', string='Loan No.')

    loan_id = fields.Many2one('aisp.loan', string='Loan No.')
    loan_amount = fields.Float(string='Loan Amount', related='loan_id.loan_amount')
    advance_amount = fields.Float(string='Advance Amount', related='loan_id.advance_deposit')
    installment_qty = fields.Integer(string='No. of Installment', related='loan_id.installment_qty')
    installment_start_date = fields.Date(string='Installment Start Date', related='loan_id.date')
    installment_line_ids = fields.One2many('aisp.installment', compute='_compute_installment_line_ids',
                                           string='Installments')
    has_due = fields.Boolean(string="Has Due Installment", related='partner_id.has_due_installment')
    due_sale_order_number = fields.Char(string='Sale Number')

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        for rec in self:
            rec.due_sale_order_number = rec.partner_id.loan_sale_order_id.name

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

    def button_add_loan(self):
        return {
            'name': "Loan Adjustment",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'loan.wizard',
            'view_id': self.env.ref('brac_loan.loan_wizard_form').id,
            'target': 'new',
            'context': {}
        }


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    is_loan_line = fields.Boolean(string='Is Loan Line', default=False, readonly=True)
    loan_installment_id = fields.Many2one('aisp.installment', string='Installment')

    def _prepare_invoice_line(self, **optional_values):
        res = super()._prepare_invoice_line(**optional_values)

        res.update(
            {
                'is_loan_line': self.is_loan_line,
                'loan_installment_id': self.loan_installment_id.id,
            }
        )
        return res
