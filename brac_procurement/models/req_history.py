from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime


class ApprovalHistory(models.Model):
    _name = 'approval.history'
    _rec_name = 'requisition_id'
    _description = 'Approval History'

    date = fields.Datetime('Date', default=fields.Datetime.now)
    stage_id = fields.Many2one('approval.line', string='Approval Stage')
    user_id = fields.Many2one('res.users', 'Action Taken By', default=lambda self: self.env.user)
    action_type = fields.Selection(
        [
            ('authorized', 'Authorized'),
            ('sent_back', 'Sent Back')
        ],
        required=True
    )
    requisition_id = fields.Many2one(
        comodel_name='purchase.requisition',
        string="Requisition Reference",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False)
    note = fields.Text('Note', translate=True)

    # @api.onchange('requisition_id')
    # def _onchange_requisition_id(self):
    #     if self.requisition_id:
    #         current_stage_sequence = self.requisition_id.stage_id.sequence
    #
    #         # Find the previous stage
    #         previous_stage = self.env['approval.line'].sudo().search(
    #             [
    #                 ('config_id', '=', self.requisition_id.stage_id.config_id.id),
    #                 ('sequence', '=', current_stage_sequence - 1),
    #             ],
    #             limit=1
    #         )
    #
    #         self.from_stage = self.requisition_id.stage_id.id
    #         self.to_stage = previous_stage.id if previous_stage else False
    #         self.user_id = self.env.user.id
    #         self.action_type = 'send_back'
    #
    #
    #
    # def send_back(self):
    #     if not self.requisition_id:
    #         raise ValidationError(_("No requisition associated with this record."))
    #
    #     current_stage_sequence = self.requisition_id.stage_id.sequence
    #
    #     # Find the previous stage in the same approval config
    #     previous_stage = self.env['approval.line'].sudo().search(
    #         [
    #             ('config_id', '=', self.requisition_id.stage_id.config_id.id),
    #             ('sequence', '=', current_stage_sequence - 1),
    #         ],
    #         limit=1
    #     )
    #
    #     if previous_stage:
    #         # Update the stage_id of the requisition to the previous stage
    #         self.requisition_id.write({'stage_id': previous_stage.id})
    #
    #         # Log the send back action in approval history
    #         self.env['approval.history'].create({
    #             'action_type': 'send_back',
    #             'requisition_id': self.requisition_id.id,
    #             'from_stage': self.requisition_id.stage_id.id,
    #             'to_stage': previous_stage.id,
    #             'user_id': self.env.user.id,
    #             'date': fields.Datetime.now()
    #         })
    #     else:
    #         raise ValidationError(_("No previous stage found to send back."))

    # @api.onchange('requisition_id')
    # def _onchange_requisition_id(self):
    #     if self.requisition_id:
    #         current_stage_sequence = self.requisition_id.stage_id.sequence
    #
    #         # Find the previous stage
    #         previous_stage = self.env['approval.line'].sudo().search(
    #             [
    #                 ('config_id', '=', self.requisition_id.stage_id.config_id.id),
    #                 ('sequence', '=', current_stage_sequence - 1),
    #             ],
    #             limit=1
    #         )
    #
    #         # self.from_stage = self.requisition_id.stage_id.id
    #         # self.to_stage = previous_stage.id if previous_stage else False
    #         # self.action_type = 'send_back'
    #




