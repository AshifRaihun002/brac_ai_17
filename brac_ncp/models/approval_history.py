from odoo import api, fields, models


class NcpApprovalHistory(models.Model):
    _name = 'ncp.approval.history'
    _description = 'NCP Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    notes = fields.Text(string="Notes")
    semen_adjustment_id = fields.Many2one('semen.adjustment', string="Semen Adjustment Ref")
    rm_adjustment_id = fields.Many2one('raw.material.adjustment', string="Raw Material Adjustment Ref")
    ncp_id = fields.Many2one('ncp.ncp', string="NCP Ref")

