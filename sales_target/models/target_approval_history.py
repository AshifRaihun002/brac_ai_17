from odoo import api, fields, models


class ApprovalHistory(models.Model):
    _name = 'target.approval.history'
    _description = 'Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'sales_target')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'sales_target')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    target_id = fields.Many2one('brac.sales.target', string="Target")
    notes = fields.Text(string="Notes", readonly=True)
