from odoo import api, fields, models


class FleetApprovalHistory(models.Model):
    _name = 'fleet.approval.history'
    _description = 'Fleet Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'fleet_cost_maintenance')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'fleet_cost_maintenance')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    notes = fields.Text(string="Notes")
    fleet_cost_maintenance_id = fields.Many2one('cost.maintenance', string='Fleet Approval Ref')

