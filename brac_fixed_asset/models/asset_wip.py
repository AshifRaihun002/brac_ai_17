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
    category_id = fields.Many2one('account.asset', domain="[('state', '=', 'model')]")
    asset_creation_date = fields.Date(string='Asset Creation Date')
    asset_id = fields.Many2one('account.asset', string='Asset')
    fixed_asset_account_id = fields.Many2one('account.account', string='Fixed Asset Account')
    journal_id = fields.Many2one('account.journal', string='Journal')
    move_id = fields.Many2one('account.move', string='Journal Entry')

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

    def create_fixed_asset(self):
        # Create a fixed asset
        if not self.asset_user_id or not self.asset_location_id:
            raise UserError(_('You must select Responsible User and Asset Location'))
        if not self.end_date:
            raise UserError(_('You must select End Date'))
        asset_vals = {
            'name': self.name,
            'model_id': self.category_id.id,
            'prorata_computation_type': 'none',
            'original_value': self.total_amount,
            'acquisition_date': self.asset_creation_date,
            'method': self.category_id.method,  # 'linear' or 'declining_balance'
            'state': 'draft',  # Initial state
            'account_asset_id': self.fixed_asset_account_id.id,
            'prorata_date': self.asset_creation_date,
            'asset_user_id': self.asset_user_id.id,
            'asset_location_id': self.asset_location_id.id,
            'department_id': self.department_id.id,
        }

        # Create the asset record
        asset = self.env['account.asset'].create(asset_vals)
        self.asset_id = asset.id

        move_vals = {
            'ref': 'WIP-{}'.format(self.name),  # Reference to the loan name
            'date': self.asset_creation_date,  # Use the current date
            'journal_id': self.journal_id.id,  # Payment journal
            'line_ids': [
                # Debit entry for the Loan Account
                (0, 0, {
                    'account_id': self.fixed_asset_account_id.id,
                    'name': _('WIP Transfer - {}'.format(self.name)),
                    'debit': self.total_amount,  # Debit the loan amount with interest

                    'credit': 0.0,
                    'analytic_distribution': {self.analytic_account_id.id: 100}
                }),
                # Credit entry for the Payment Journal
                (0, 0, {
                    'account_id': self.wip_account_id.id,
                    'name': _('WIP Transfer - {}'.format(self.name)),
                    'credit': self.total_amount,  # Credit the loan amount with interest
                    'debit': 0.0,
                    'analytic_distribution': {self.analytic_account_id.id: 100}
                }),
            ],
        }

        # Create the account move (journal entry)
        move = self.env['account.move'].create(move_vals)

        # Post the journal entry to validate it
        move.action_post()
        self.move_id = move.id
        self.state = 'done'

    def confirm(self):
        for rec in self:
            rec.state = 'confirmed'

    @api.depends('move_line_ids')
    def _compute_related_purchase_value(self):
        for asset in self:
            asset.related_purchase_value = sum(asset.move_line_ids.mapped('balance'))