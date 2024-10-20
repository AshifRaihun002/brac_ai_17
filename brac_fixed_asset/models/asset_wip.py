from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AssetWip(models.Model):
    _name = 'asset.wip'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Asset Wip'

    name = fields.Char(string='Name', required=True)
    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date')
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.user.company_id)
    total_amount = fields.Float(string='Total Amount', required=True, compute='_compute_value')
    move_line_ids = fields.Many2many('account.move.line', string='Bills')
    wip_account_id = fields.Many2one('account.account', string='Wip Account')
    analytic_account_id = fields.Many2one('account.analytic.account', string='Analytic Account')

    asset_user_id = fields.Many2one('hr.employee', string='Responsible User')
    asset_location_id = fields.Many2one('stock.warehouse', string='Asset Location')
    department_id = fields.Many2one('hr.department', string='Department')

    state = fields.Selection([('draft', 'Draft'),
                              ('confirmed', 'Confirmed'),
                              ('done', 'Closed'),
                              ('cancel', 'Cancelled'),], default='draft', string='Status',
                             required=True, tracking=True)
    related_purchase_value = fields.Float(string='Related Purchase Value', compute='_compute_related_purchase_value')

    @api.depends('move_line_ids', 'move_line_ids.account_id')
    def _compute_value(self):
        for record in self:
            if not record.move_line_ids:
                record.total_amount = record.total_amount or False
                continue
            if any(line.move_id.state == 'draft' for line in record.move_line_ids):
                raise UserError(_("All the lines should be posted"))
            record.total_amount = record.related_purchase_value
            # if record.non_deductible_tax_value:
            #     record.original_value += record.non_deductible_tax_value

    @api.depends('move_line_ids')
    def _compute_related_purchase_value(self):
        for asset in self:
            asset.related_purchase_value = sum(asset.move_line_ids.mapped('balance'))