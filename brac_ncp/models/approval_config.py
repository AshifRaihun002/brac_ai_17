from odoo import api, fields, models, _


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('ncp', 'NCP')], ondelete={'ncp': 'set default'})
