from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AssetTransfer(models.Model):
    _name = 'asset.transfer'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Asset Transfer'

    name = fields.Char(string='Asset Transfer Reference', required=True, copy=False, readonly=True, index=True, default='New')
    asset_id = fields.Many2one('account.asset', string='Asset', required=True, domain="[('state', '!=', 'model')]")
    asset_account_id = fields.Many2one('account.account', string='Account', related='asset_id.account_asset_id')
    from_location = fields.Many2one('stock.warehouse', string='From Location')
    to_location = fields.Many2one('stock.warehouse', string='To Location')
    transfer_date = fields.Date(string='Transfer Date', required=True, default=fields.Date.today)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('transfer', 'Transferred'),
        ('done', 'Done'),
        ('cancel', 'Cancelled'),
    ], string='Status', default='draft')
    product_id = fields.Many2one('product.product', string='Product')
    picking_id = fields.Many2one('stock.picking', string='Transfer')
    inter_cost_center = fields.Boolean(string='Inter Cost Center')
    from_analytic_account_id = fields.Many2one('account.analytic.account', string='From Cost Center')
    to_analytic_account_id = fields.Many2one('account.analytic.account', string='To Cost Center')
    book_value = fields.Float(string='Book Value')
    debit_note_id = fields.Many2one('debit.note', string='Debit Note')
    credit_note_id = fields.Many2one('credit.note', string='Credit Note')
    from_user_id = fields.Many2one('hr.employee', string='From User')
    to_user_id = fields.Many2one('hr.employee', string='To User')
    from_department_id = fields.Many2one('hr.department', string='From Department')
    to_department_id = fields.Many2one('hr.department', string='To Department')
    fixed_asset_account_id = fields.Many2one('account.account', string='Fixed Asset Account',
                                             domain="[('account_type', 'in', ('asset_fixed', 'asset_non_current', 'asset_current'))]")
    depreciation_account_id = fields.Many2one('account.account', string='Depreciation Account',
                                             domain="[('account_type', 'in', ('asset_fixed', 'asset_non_current', 'asset_current'))]")
    from_ho_account_id = fields.Many2one('account.account', string='From C/A')
    to_ho_account_id = fields.Many2one('account.account', string='To C/A')

    @api.onchange('asset_id')
    def onchange_asset_id(self):
        for rec in self:
            if rec.asset_id:
                rec.product_id = rec.asset_id.product_id if rec.asset_id.product_id else False
                rec.from_location = rec.asset_id.asset_location_id
                rec.from_department_id = rec.asset_id.department_id
                rec.from_user_id = rec.asset_id.asset_user_id
                rec.book_value = rec.asset_id.book_value
                rec.fixed_asset_account_id = rec.asset_id.account_asset_id
                rec.depreciation_account_id = rec.asset_id.account_depreciation_id

    @api.model
    def create(self, vals):
        if 'name' not in vals or vals['name'] == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('asset.transfer')

        return super(AssetTransfer, self).create(vals)

    def action_transfer(self):
        self.ensure_one()

        if not self.from_location or not self.to_location:
            raise UserError(_("Please select both from and to locations."))

        if not self.product_id:
            raise UserError(_("Please select a product to transfer."))

        picking = self.env['stock.picking'].sudo().create({
            'origin': self.name,
            'location_id': self.from_location.lot_stock_id.id,
            'location_dest_id': self.to_location.lot_stock_id.id,
            'picking_type_id': self.from_location.int_type_id.id,
            'state': 'draft',
        })


        self.env['stock.move'].create({
            'name': self.product_id.name,
            'product_id': self.product_id.id,
            'product_uom_qty': 1,
            'product_uom': self.product_id.uom_id.id,
            'location_id': self.from_location .lot_stock_id.id,
            'location_dest_id': self.to_location.lot_stock_id.id,
            'picking_id': picking.id,
        })

        self.picking_id = picking.id
        self.state = 'transfer'

        return {
            'name': _('Stock Picking'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'stock.picking',
            'type': 'ir.actions.act_window',
            'res_id': picking.id,
        }

    def create_debit_note(self):
        for rec in self:
            if not all([
                rec.from_ho_account_id, rec.to_ho_account_id,
                rec.from_analytic_account_id, rec.to_analytic_account_id,
                rec.depreciation_account_id, rec.fixed_asset_account_id
            ]):
                raise UserError(_('Please select all the required fields!'))

            original_value = rec.asset_id.original_value
            depreciated_value = original_value - rec.asset_id.book_value

            debit_note = rec.prepare_debit_note(
                rec.from_ho_account_id, rec.to_ho_account_id,
                rec.from_analytic_account_id, rec.to_analytic_account_id,
                rec.depreciation_account_id, depreciated_value, rec.transfer_date
            )

            credit_note = rec.prepare_credit_note(
                rec.from_ho_account_id, rec.to_ho_account_id,
                rec.from_analytic_account_id, rec.to_analytic_account_id,
                rec.fixed_asset_account_id, original_value, rec.transfer_date
            )

            rec.debit_note_id = debit_note.id
            rec.credit_note_id = credit_note.id
            rec.state = 'done'

    def prepare_debit_note(self, from_ho_account_id, to_ho_account_id, from_analytic_account_id, to_analytic_account_id,
                           depreciation_account_id, depreciated_value, transfer_date):
        return self.env['debit.note'].sudo().create({
            'note_type': 'inter_cost_center',
            'date': transfer_date,
            'from_ho_account_id': from_ho_account_id.id,
            'to_ho_account_id': to_ho_account_id.id,
            'from_analytic_account_id': from_analytic_account_id.id,
            'to_analytic_account_id': to_analytic_account_id.id,
            'line_ids': [(0, 0, {
                'product_id': self.product_id.id,
                'account_id': depreciation_account_id.id,
                'cost': depreciated_value,
            })]
        })

    def prepare_credit_note(self, from_ho_account_id, to_ho_account_id, from_analytic_account_id,
                            to_analytic_account_id, fixed_asset_account_id, original_value, transfer_date):
        return self.env['credit.note'].sudo().create({
            'note_type': 'inter_cost_center',
            'date': transfer_date,
            'from_ho_account_id': from_ho_account_id.id,
            'to_ho_account_id': to_ho_account_id.id,
            'from_analytic_account_id': from_analytic_account_id.id,
            'to_analytic_account_id': to_analytic_account_id.id,
            'line_ids': [(0, 0, {
                'product_id': self.product_id.id,
                'account_id': fixed_asset_account_id.id,
                'cost': original_value,
            })]
        })

    # def action_close(self):
    #     for rec in self:
    #         rec.state = 'done'

    def action_cancel(self):
        for record in self:
            record.state = 'cancel'