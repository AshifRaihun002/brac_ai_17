from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add=[('sales_target', 'Sales Target'), ('target_revise', 'Target Revise')],
        ondelete={'sales_target': 'set default', 'target_revise': 'set default'})
