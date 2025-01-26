from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.fields import Command


class AdjustmentWizard(models.TransientModel):
    _name = 'adjustment.wizard'

    invoice_id = fields.Many2one('account.move', default=lambda self: self.env.context.get('active_id'))
    aisp_id = fields.Many2one('res.partner')
    aisp_brac_id = fields.Char(string="AISP ID", related='aisp_id.aisp_id')
    advance_id = fields.Many2one('brac.advance.management',
                                 domain="""[('aisp_id', '=', aisp_id), ('state', '=', 'approved'), ('remaining_amount', '>', 0)]""")
    advance_amount = fields.Float(string='Advance amount', related='advance_id.advance_received')
    adjusted_amount = fields.Float(string='Previous Adjusted amount', related='advance_id.adjusted_amount')
    adjustment_date = fields.Date(string='Adjustment Date', default=fields.Date.today)
    amount = fields.Float(string='Invoice Amount')
    remaining_amount = fields.Float(string='Remaining Amount', related='advance_id.remaining_amount')

    def adjust(self):
        lines = self.env['account.move.line']

        adjust_move_line = self.advance_id.move_id.line_ids.filtered(lambda
                                                                         line: line.account_id.account_type == 'liability_payable' and line.partner_id == self.advance_id.aisp_id)
        if not adjust_move_line:
            raise ValidationError(_('No adjustable line found'))
        lines += adjust_move_line

        invoice_line_ids = self.invoice_id.line_ids.filtered(lambda
                                                                 line: line.account_id == self.advance_id.aisp_id.property_account_receivable_id and not line.reconciled)

        lines += invoice_line_ids

        wizard = self.env['account.reconcile.wizard'].with_context(
            active_model='account.move.line',
            active_ids=lines.ids,
        ).new({'allow_partials': True, 'date': self.adjustment_date, })
        res = wizard.reconcile()

        self.env['advance.adjustment'].create(
            {
                'invoice_id': self.invoice_id.id,
                'amount': self.amount if self.amount <= self.remaining_amount else self.remaining_amount,
                'advance_id': self.advance_id.id,
                'adjustment_date': self.adjustment_date,
                'sale_order_ids': [Command.set(invoice_line_ids.move_id.line_ids.sale_line_ids.order_id.ids)]
            }
        )
        self._cr.commit()

    @api.constrains('amount', 'invoice_id')
    def check_amount(self):
        for rec in self:
            if rec.amount > rec.invoice_id.amount_residual:
                raise ValidationError(_('Amount cannot be greater than invoice Due amount.'))
            # if rec.amount > rec.advance_amount:
            #     raise ValidationError(_('Amount cannot be greater than advance amount.'))
            # if rec.amount > rec.advance_amount - rec.adjusted_amount:
            #     raise ValidationError(_('Amount cannot be greater than remaining advance amount.'))
