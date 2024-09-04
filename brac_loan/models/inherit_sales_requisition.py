from odoo import api, fields, models, _
from odoo.exceptions import UserError

class SalesRequisition(models.Model):
    _inherit = 'sales.requisition'
    _description = 'Sales Requisition'

    # Existing fields and methods...

    loan_id = fields.Many2one('aisp.loan', string="Generated Loan", readonly=True)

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
                'product_id': line.product_id.id,
                'product_qty': line.product_qty,
                'product_uom_id': line.product_uom_id.id,
                'price_unit': line.price_unit,
                'price_subtotal': line.price_subtotal,
            }))

        # Create the loan record
        loan_vals = {
            'aisp_id': self.aisp_id.id,
            'mobile': self.aisp_id.phone,
            'aisp_emp_type': 'old',  # Assuming you set this manually or based on some logic
            'package_price_total': self.total_amount,
            'loan_amount': self.remaining_amount,  # or some other logic to determine the loan amount
            'advance_deposit': self.received_amount,
            'loan_purpose': 'Purpose description from requisition or predefined',
            'requisition_id': self.id,
            'order_line_ids': loan_order_lines,
            'installment_qty': 10,  # Example: Set default number of installments
            'date': fields.Date.today(),  # Example: Start from today
            'due_day': 15,  # Example: Set a default due day
        }

        loan = self.env['aisp.loan'].create(loan_vals)

        # Link the generated loan to the requisition
        self.loan_id = loan.id

        return {
            'name': _('AISP Loan'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'aisp.loan',
            'type': 'ir.actions.act_window',
            'res_id': loan.id,
        }
