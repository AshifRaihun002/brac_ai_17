from odoo import api, fields, models


class AispInstallment(models.Model):
    _name = 'aisp.installment'
    _description = 'AISP Installment'

    name = fields.Char(string="Installment No.", readonly=True)
    sequence = fields.Char(string='Installment')
    aisp_id = fields.Many2one("res.partner")
    aisp_loan_id = fields.Many2one("aisp.loan")
    account_move_id = fields.Many2one("account.move")
    payment_id = fields.Many2one("account.payment")
    amount = fields.Float(string="Amount", readonly=True)
    status = fields.Selection([('draft', 'Draft'), ('due', 'Due'), ('paid', 'Paid')], default='draft')
    from_date = fields.Date(string='Installment Date')
    due_date = fields.Date(string='Due Date')
    to_date = fields.Date(string='End Date')
    payment_date = fields.Date(string='Payment Date')
    payment_ids = fields.Many2many('account.payment', string='Payments', readonly=True)
    adjustment_move_id = fields.Many2one("account.move")

    def pay(self):
        self.ensure_one()
        return self.with_context(loan_installment_id=self.id).aisp_loan_id.invoice_id.line_ids.action_register_payment()

    @api.onchange('status')
    def _set_aisp_due(self):
        for rec in self:
            rec.aisp_loan_id.aisp_id._compute_has_due()
