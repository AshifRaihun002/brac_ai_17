from odoo import api, fields, models, _
from odoo.exceptions import UserError


class PaymentWizard(models.TransientModel):
    _name = 'payment.wizard'
    _description = 'Payment Wizard'

    payment_journal_id = fields.Many2one('account.journal', string='Payment Journal',
                                         domain=[('type', 'in', ('bank', 'cash'))], required=True)
    payment_date = fields.Date(string='Payment Date', required=True)
    attp_id = fields.Many2one('advance.third.party', string="Advance To Third Party Ref", readonly=True)

    @api.model
    def default_get(self, fields):
        res = super(PaymentWizard, self).default_get(fields)
        # Get the context animal_id and set it as default
        if self.env.context.get('default_advance_to_third_party_id'):
            res['attp_id'] = self.env.context['default_advance_to_third_party_id']
        return res

    def button_register_payment(self):
        for rec in self:
            # Find the first adjustment line in the 'due' state
            due_amount = rec.attp_id.total_amount

            if not due_amount:
                raise UserError(_("There are no due amount to register payment"))
            if not rec.payment_journal_id:
                raise UserError(_("Please select a Payment Journal"))

            # Create the payment move (this assumes you have the necessary logic to create the move)
            move_vals = {
                'name': '/',
                'state': 'draft',
                'ref': f"Payment for {rec.attp_id.name} - {rec.attp_id.payment_schedule_id.name}",
                'date': rec.payment_date,
                'journal_id': rec.payment_journal_id.id,
                'advance_to_third_party_id': rec.attp_id.id,
                'line_ids': [
                    (0, 0, {
                        'account_id': rec.attp_id.debit_account_id.id,
                        'name': f"Payment for {rec.attp_id.name} - {rec.attp_id.payment_schedule_id.name}",
                        'debit': due_amount,
                        'credit': 0.0,
                        'analytic_distribution': {rec.attp_id.analytic_account_id.id: 100}
                    }),
                    (0, 0, {
                        'account_id': rec.payment_journal_id.default_account_id.id,
                        'name': f"Payment for {rec.attp_id.name} - {rec.attp_id.payment_schedule_id.name}",
                        'debit': 0.0,
                        'credit': due_amount,
                        'analytic_distribution': {rec.attp_id.analytic_account_id.id: 100}
                    }),
                ],
            }

            move = self.env['account.move'].sudo().create(move_vals)
            move.action_post()

            rec.attp_id.payment_schedule_id.status = 'paid'

            rec.attp_id.state = 'paid'
            rec.attp_id.message_post(body=_(
                f"Payment is done for {rec.attp_id.name} {rec.attp_id.payment_schedule_id.name} ."
            ))


