from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class LoanSendBclWizard(models.TransientModel):
    _name = 'sent.back.wizard.loan'


    note = fields.Text(string='Note')

    def send_back_loan(self):
        loan_id = self.env.context.get('active_id')
        emp_loan = self.env['employee.loan.management'].browse(loan_id)
        if not emp_loan:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = emp_loan.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', emp_loan.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order = 'sequence desc', limit=1
        )

        if previous_stage:
            # Update the stage_id of the requisition to the previous stage

            # Log the send back action in approval history
            self.env['loan.approval.history'].create({
                'action_type': 'sent_back',
                'loan_id': loan_id,
                'stage_id': emp_loan.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            emp_loan.write({'stage_id': previous_stage.id})
        else:
            raise ValidationError(_("No previous stage found to send back."))