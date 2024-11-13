from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('aisp_approval', 'AISP Approval')],
                                     ondelete={'aisp_approval': 'set default'})
