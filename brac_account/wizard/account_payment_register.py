from odoo import models, fields, api, _


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    bull_station_id = fields.Many2one('bull.station', string='Bull Station')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)

        bull_station_id = self.env.context.get('default_bull_station_id')
        if bull_station_id:
            res.update({
                'bull_station_id': bull_station_id
            })

        return res

    def _create_payment_vals_from_wizard(self, batch_result):
        payment_vals = super(AccountPaymentRegister, self)._create_payment_vals_from_wizard(batch_result)

        bull_station_id = self.bull_station_id.id if self.bull_station_id else False
        if bull_station_id:
            payment_vals.update({
                'bull_station_id': bull_station_id
            })

        return payment_vals

    # def _create_payments(self):
    #     self.ensure_one()
    #     if self.payment_type == 'outbound':
    #         batches = self._get_batches()
    #         first_batch_result = batches[0]
    #         edit_mode = self.can_edit_wizard and (len(first_batch_result['lines']) == 1 or self.group_payment)
    #         to_process = []
    #
    #         if edit_mode:
    #             payment_vals = self._create_payment_vals_from_wizard(first_batch_result)
    #             to_process.append({
    #                 'create_vals': payment_vals,
    #                 'to_reconcile': first_batch_result['lines'],
    #                 'batch': first_batch_result,
    #             })
    #         else:
    #             # Don't group payments: Create one batch per move.
    #             if not self.group_payment:
    #                 new_batches = []
    #                 for batch_result in batches:
    #                     for line in batch_result['lines']:
    #                         new_batches.append({
    #                             **batch_result,
    #                             'payment_values': {
    #                                 **batch_result['payment_values'],
    #                                 'payment_type': 'inbound' if line.balance > 0 else 'outbound'
    #                             },
    #                             'lines': line,
    #                         })
    #                 batches = new_batches
    #
    #             for batch_result in batches:
    #                 to_process.append({
    #                     'create_vals': self._create_payment_vals_from_batch(batch_result),
    #                     'to_reconcile': batch_result['lines'],
    #                     'batch': batch_result,
    #                 })
    #
    #         payments = self._init_payments(to_process, edit_mode=edit_mode)
    #         for vals in to_process:
    #             payment = vals['payment']
    #             payment.write(
    #                 {
    #                     'bill_reconcile_move_line_ids': [(6, 0, vals['to_reconcile'].ids)]
    #                 }
    #             )
    #         return payments
    #     else:
    #         return super()._create_payments()
    #
    # def action_create_payments(self):
    #     payments = self._create_payments()
    #
    #     if self.payment_type == 'outbound':
    #         self = self.with_context(dont_redirect_to_payments=False)
    #
    #     if self._context.get('dont_redirect_to_payments'):
    #         return True
    #
    #     action = {
    #         'name': _('Payments'),
    #         'type': 'ir.actions.act_window',
    #         'res_model': 'account.payment',
    #         'context': {'create': False},
    #     }
    #     if len(payments) == 1:
    #         action.update({
    #             'view_mode': 'form',
    #             'res_id': payments.id,
    #         })
    #     else:
    #         action.update({
    #             'view_mode': 'tree,form',
    #             'domain': [('id', 'in', payments.ids)],
    #         })
    #     return action