from odoo import models, fields, api, _


class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add=[('requisition', 'Requisition')], ondelete={'requisition': 'set default'}
    )
    approval_subtype = fields.Selection([('bs_own_location', 'BS Own Purchase'), ('local_purchase', 'Local Purchase')],
                                        string='Approval Subtype')
