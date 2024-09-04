from odoo import api, fields, models


class AnimalApprovalHistory(models.Model):
    _inherit = 'animal.approval.history'

    lease_land_id = fields.Many2one('lease.land', string="Lease Land", readonly=True)
