from odoo import api, fields, models


class ApprovalHistory(models.Model):
    _name = 'sales.requisition.approval.history'
    _description = 'Approval History'
    _order = 'date desc'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'sales_requisition')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'sales_requisition')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    req_id = fields.Many2one('sales.requisition', string="Sales Requisition")
    notes = fields.Text(string="Notes", readonly=True)


class DamageApprovalHistory(models.Model):
    _name = 'damage.replacement.request.approval.history'
    _description = 'Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'damage_replacement_request')]",
                                    readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'damage_replacement_request')]",
                                  readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    damage_req_id = fields.Many2one('damage.replacement.request', string="Damage Request")
    notes = fields.Text(string="Notes", readonly=True)


class MarketReturnApprovalHistory(models.Model):
    _name = 'market.return.request.approval.history'
    _description = 'Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'damage_replacement_request')]",
                                    readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'damage_replacement_request')]",
                                  readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    return_id = fields.Many2one('market.return', string="Market Return")
    notes = fields.Text(string="Notes", readonly=True)
