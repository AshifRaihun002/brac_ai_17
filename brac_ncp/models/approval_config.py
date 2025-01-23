from odoo import api, fields, models, _


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('ncp', 'NCP'), ('rm_adjustment', 'Raw Material Adjustment'),
                                                    ('semen_adjustment', 'Semen Adjustment')],
                                     ondelete={'ncp': 'set default', 'rm_adjustment': 'set default',
                                               'semen_adjustment': 'set default'})

    ncp_approval_subtype = fields.Selection([('asc', 'ASC'), ('lab', 'Lab'), ('supply_chain', 'Supply Chain')],
                                            string="Approval Sub-type", tracking=True)
