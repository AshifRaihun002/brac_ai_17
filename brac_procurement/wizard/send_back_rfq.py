from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SentBackWizardRfq(models.TransientModel):
    _name = 'sent.back.wizard.rfq'

    note = fields.Text(string='Note')

    def send_back_rfq(self):
        rfq_id = self.env.context.get('active_id')
        rfq = self.env['request.for.quotation'].browse(rfq_id)
        if not rfq_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = rfq.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', rfq.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order = 'sequence desc', limit=1
        )

        if previous_stage:
            # Update the stage_id of the requisition to the previous stage

            # Log the send back action in approval history
            self.env['rfq.approval.history'].create({
                'action_type': 'sent_back',
                'rfq_id': rfq_id,
                'stage_id': rfq.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            rfq.write({'stage_id': previous_stage.id})
        else:
            raise ValidationError(_("No previous stage found to send back."))