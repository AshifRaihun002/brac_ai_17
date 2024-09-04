from odoo import api, fields, models, _


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('lease_land', 'Lease Land')],
                                     ondelete={'lease_land': 'set default'})
