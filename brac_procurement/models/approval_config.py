from odoo import models, fields, api, _


class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add=[('requisition', 'Requisition')], ondelete={'requisition': 'set default'}
    )
    approval_subtype = fields.Selection([('central', 'BS Own Purchase'), ('local', 'Local Purchase')],
                                        string='Approval Subtype')
