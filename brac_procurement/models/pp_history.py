from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime

class ProcurementApprovalHistory(models.Model):
    _name = 'pp.approval.history'
    _inherit = ['mail.thread']
    _description = 'PP Approval History'

    date = fields.Datetime('Date', default=fields.Datetime.now)
    # from_stage = fields.Many2one('approval.config', string="From Stage")
    # to_stage = fields.Many2one('approval.config', string='To Stage')
    user_id = fields.Many2one('res.users', 'User', default=lambda self: self.env.user)
    action_type = fields.Selection(
        [
            ('create', 'Create'),
            ('approval', 'Approval'),
            ('cancel', 'Cancel'),
            ('reset', 'Reset'),
            ('send_back', 'Send Back'),
        ],
        required=True
    )
    pp_id = fields.Many2one(
        comodel_name='procurement.process',
        string="PP Reference",
        required=True,
        ondelete='cascade',  # Ensure that related records are handled
        index=True,
        copy=False
    )
    note = fields.Text('Note', translate=True)

    # @api.onchange('rfq_id')
    # def _onchange_requisition_id(self):
    #     if self.requisition_id:
    #         current_stage_sequence = self.requisition_id.stage_id.sequence
    #         previous_stage = self.env['approval.config'].sudo().search(
    #             [
    #                 ('approval_module', '=', 'misl_requisition_approve'),
    #                 ('approval_type', '=', 'requisition'),
    #                 ('sequence', '=', current_stage_sequence - 1),
    #             ],
    #             limit=1
    #         )
    #
    #         self.from_stage = self.requisition_id.stage_id.id
    #         self.to_stage = previous_stage.id
    #         self.user_id = self.env.user.id
    #         self.action_type = 'send_back'
    #
    # def send_back(self):
    #     current_stage_sequence = self.requisition_id.stage_id.sequence
    #     previous_stage = self.env['approval.config'].sudo().search(
    #         [
    #             ('approval_module', '=', 'misl_requisition_approve'),
    #             ('approval_type', '=', 'requisition'),
    #             ('sequence', '=', current_stage_sequence - 1),
    #         ],
    #         limit=1
    #     )
    #     if previous_stage:
    #         self.requisition_id['stage_id'] = previous_stage.id