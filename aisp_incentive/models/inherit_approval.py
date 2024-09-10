from odoo import api, fields, models


class IncentiveApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('aisp_incentive', 'Aisp Incentive')],
                                     ondelete={'aisp_incentive': 'set default'})


class IncentiveApprovalHistory(models.Model):
    _name = 'aisp.incentive.approval.history'
    _description = 'Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'aisp_incentive')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'aisp_incentive')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    incentive_id = fields.Many2one('aisp.incentive', string="AISP Incentive")
    notes = fields.Text(string="Notes", readonly=True)
