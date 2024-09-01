from odoo import api, fields, models


class AnimalApprovalHistory(models.Model):
    _inherit = 'animal.approval.history'

    ncp_id = fields.Many2one('ncp.ncp', string="NCP", readonly=True)
