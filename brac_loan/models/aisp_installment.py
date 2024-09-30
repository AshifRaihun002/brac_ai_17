from odoo import api, fields, models


class AispInstallment(models.Model):
    _name = 'aisp.installment'
    _description = 'AISP Installment'

    name = fields.Char(string="Installment No.", readonly=True)
    sequence = fields.Char(string='Installment')
    aisp_loan_id = fields.Many2one("aisp.loan")
    account_move_id = fields.Many2one("account.move")
    payment_id = fields.Many2one("account.payment")
    amount = fields.Float(string="Amount", readonly=True)
    status = fields.Selection([('draft', 'Draft'), ('due', 'Due'), ('paid', 'Paid')], default='draft' )
    from_date = fields.Date(string='Installment Date')
    due_date = fields.Date(string='Installment Date')
    to_date = fields.Date(string='Due Date')
