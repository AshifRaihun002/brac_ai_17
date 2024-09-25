from odoo import api, fields, models, _


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('ncp', 'NCP'), ('rm_adjustment', 'Raw Material Adjustment')],
                                     ondelete={'ncp': 'set default', 'rm_adjustment': 'set default'})
