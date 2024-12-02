from odoo import api, fields, models, _
from odoo.exceptions import UserError


class SalesRequisition(models.Model):
    _inherit = 'sales.requisition'
    _description = 'Sales Requisition'

    # Existing fields and methods...

    loan_id = fields.Many2one('aisp.loan', string="Generated Loan", readonly=True)
    credit_amount = fields.Float(string="Credit Amount", readonly=False)
    loan_purpose = fields.Char(string='Loan Purpose', tracking=True)
    loan_status = fields.Selection(
        [('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved'),
         ('canceled', 'Canceled')], related='loan_id.state', string="Loan Status", readonly=True)

    @api.constrains('credit_amount')
    def _check_validation_credit_amount(self):
        if self.credit_amount > self.remaining_amount:
            raise UserError(_("Credit amount cannot be greater than remaining amount."))

    def action_generate_loan(self):
        self.ensure_one()

        if self.state != 'approved':
            raise UserError(_("You can only generate a loan from an approved requisition."))

        # Check if loan is already generated
        if self.loan_id:
            raise UserError(_("Loan has already been generated for this requisition."))

        # Prepare loan order line data based on requisition lines
        loan_order_lines = []
        for line in self.requisition_line_ids:
            loan_order_lines.append((0, 0, {
                'product_id': line.product_variant_id.id,
                'product_qty': line.product_qty,
                'product_uom_id': line.product_uom_id.id,
                'price_unit': line.price_unit,
                'price_subtotal': line.price_subtotal,
            }))

        # Create the loan record
        loan_vals = {
            'default_aisp_id': self.aisp_id.id,
            'default_mobile': self.aisp_id.phone,
            # 'default_aisp_emp_type': 'old',  # Assuming you set this manually or based on some logic
            'default_package_price_total': self.total_amount,
            'default_loan_amount': self.credit_amount,  # or some other logic to determine the loan amount
            # 'default_advance_deposit': self.advanced_amount,
            'default_loan_purpose': self.loan_purpose if self.loan_purpose else "Materials",
            'default_requisition_id': self.id,
            'default_order_line_ids': loan_order_lines,
            # 'default_installment_qty': 10,  # Example: Set default number of installments
            # 'default_date': fields.Date.today(),  # Example: Start from today
            'default_installment_category': 'monthly',
        }

        # Link the generated loan to the requisition
        # self.loan_id = loan.id

        return {
            'name': _('AISP Loan'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'aisp.loan',
            'type': 'ir.actions.act_window',
            'context': loan_vals,
        }
