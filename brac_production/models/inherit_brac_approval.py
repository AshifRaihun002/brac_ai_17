from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('production_budget', 'Production Budget')],
                                     ondelete={'production_budget': 'set default'})
