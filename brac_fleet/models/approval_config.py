from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('fleet_cost_maintenance', 'Fleet Cost Maintenance')],
                                     ondelete={'fleet_cost_maintenance': 'set default'})
