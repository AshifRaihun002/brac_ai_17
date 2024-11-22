from odoo import api, fields, models


class LeaseLandApprovalHistory(models.Model):
    _name = 'lease.land.approval.history'
    _description = 'Lease Land Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'lease_land')]",
                                    readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'lease_land')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    notes = fields.Text(string="Notes")
    lease_land_id = fields.Many2one('lease.land', string="Lease Land", readonly=True)
