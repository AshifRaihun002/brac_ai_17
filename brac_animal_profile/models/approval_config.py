from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('culling', 'Culling'), ('name_approval', 'Name Approval')],
                                     ondelete={'culling': 'set default', 'name_approval': 'set default'})
