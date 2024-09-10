from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class AutomaticEntryWizard(models.TransientModel):
    _name = 'incentive.send.back.wizard'

    notes = fields.Text(string="Send Back Notes")

    # @api.model
    # def create(self, vals):
    #     if vals.get('approval_history_id'):
    #         approval_history = self.env['target.approval.history'].browse(vals['approval_history_id'])
    #         vals['notes'] = approval_history.notes
    #     return super(AutomaticEntryWizard, self).create(vals)

    def button_confirm_sent_back(self):
        active_model = self.env.context.get('active_model')
        active_id = self.env.context.get('active_id')
        record = self.env[active_model].browse(active_id)
        record.sent_back(notes=self.notes)
        return {'type': 'ir.actions.act_window_close'}
