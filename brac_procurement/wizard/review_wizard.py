from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class ReqReviewWizard(models.TransientModel):
    _name = 'req.review.wizard'

    note = fields.Text(string='Note')

    def req_review_wizard(self):
        """Review wizard for Purchase Requisitions.
        It will take note and state -> `approval_pending` and stage_id -> `1st option`.
        REQ-`is_review` -> True.
        And only access user will be edit lines `product price` only.
        """

        requisition_id = self.env.context.get('active_id')
        requisition = self.env['brac.purchase.requisition'].browse(requisition_id)

        if not requisition:
            raise ValidationError(_("No requisition associated with this record."))

        # Validation: Check if the requisition is already in 'done' state
        if requisition.state != 'done':
            raise UserError(_('Only completed requisitions can be reviewed and reset.'))

        # Find the first stage in the approval workflow
        approval_config = self.env["approval.config"].search([("approval_type", "=", 'requisition')], limit=1)
        if not approval_config:
            raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

        # Fetch the first stage by finding the minimum sequence stage
        first_stage = self.env['approval.line'].sudo().search(
            [('config_id', '=', approval_config.id)],
            order='sequence asc',
            limit=1
        )

        if not first_stage:
            raise UserError(_('No stages are defined for the requisition workflow.'))

        # Reset the requisition to the first stage and back to draft
        requisition.write({
            'stage_id': first_stage.id,
            'state': 'approval_pending'
        })
        requisition.line_ids.write({'state': 'approval_pending'})

        # Prepare history data for the reset
        history_data = {
            'action_type': 'reset_to_draft',
            'requisition_id': requisition.id,
            'stage_id': first_stage.id,
            'user_id': self.env.user.id,
            'note': self.note,
            'date': fields.Datetime.now()
        }
        self.env['req.approval.history'].create(history_data)
        requisition.is_review = True
