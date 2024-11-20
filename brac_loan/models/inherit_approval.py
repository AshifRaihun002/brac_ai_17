from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('aisp_loan', 'AISP Loan')], ondelete={'aisp_loan': 'set default'})
