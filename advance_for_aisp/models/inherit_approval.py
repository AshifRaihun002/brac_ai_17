from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('aisp_advance', 'Advance Management')], ondelete={'aisp_advance': 'set default'})
