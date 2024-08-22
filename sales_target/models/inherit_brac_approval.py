from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('sales_target', 'Sales Target')], ondelete={'sales_target': 'set default'})
