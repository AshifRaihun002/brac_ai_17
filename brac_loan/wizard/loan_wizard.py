from odoo import models, fields, api, _


class LoanWizard(models.TransientModel):
    _name = 'loan.wizard'

    installment_id = fields.Many2one('aisp.installment', string='Installment No.', domain="""[('aisp_loan_id', '=', loan_id), ('status', '=', 'due')]""")
    amount = fields.Float(string='Loan Amount', related='installment_id.amount')
    order_id = fields.Many2one('sale.order', stirng='Order No.', default=lambda self: self.env.context.get('active_id'))
    partner_id = fields.Many2one('res.partner', 'AISP', related='order_id.partner_id')
    aisp_id = fields.Char(related='partner_id.aisp_id')
    loan_id = fields.Many2one('aisp.loan', 'Loan No.', domain="""[('aisp_id', '=', partner_id)]""")

    def button_add_loan(self):
        loan_product = self.env['ir.config_parameter'].sudo().get_param('aisp_loan.loan_product_id')
        loan_product_variant = self.env['product.product'].sudo().browse(int(loan_product))
        order_id =  self.env.context.get('active_id')
        loan_line_vals = {
            'product_id': loan_product_variant.id,
            'name': 'Loan Adjustment-' + self.installment_id.display_name,
            'loan_installment_id': self.installment_id.id,
            'product_uom_qty': 1,
            'product_uom': loan_product_variant.uom_id.id,
            'price_unit': float(self.amount),
            'is_loan_line': True,
        }
        self.order_id.order_line = [(0, 0, loan_line_vals)]