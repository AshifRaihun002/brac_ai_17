from odoo import api, fields, models


class AnimalApprovalHistory(models.Model):
    _name = 'animal.approval.history'
    _description = 'Animal Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'culling')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'culling')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    culling_id = fields.Many2one('animal.culling', string="Culling Ref")
    name_approval_id = fields.Many2one('name.approval', string="Name Approval Ref")
    notes = fields.Text(string="Notes")
