from odoo import models, fields, api, _


class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add=[('requisition', 'Requisition')], ondelete={'requisition': 'set default'}
    )
    approval_subtype = fields.Selection([('central', 'Via Supply Chain'), ('local', 'BS Own Purchase')],
                                        string='Approval Subtype')

class ApprovalLine(models.Model):
    _inherit = 'approval.line'

    is_email_send = fields.Boolean(
        string="Email Send",
        default=False
    )
