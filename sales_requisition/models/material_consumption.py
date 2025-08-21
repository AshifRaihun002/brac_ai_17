from odoo import models, fields, api, _
from odoo.exceptions import UserError


class MaterialConsumption(models.Model):
    _name = 'material.consumption'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Material Consumption'

    name = fields.Char(string="Reference", default='New', required=True, copy=False, readonly=True)
    date = fields.Date(string='Date', tracking=True)
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse', tracking=True, required=True)
    location_id = fields.Many2one('stock.location', string='Location', tracking=True, required=True,
                                  domain="[('usage', '=', 'internal'), ('warehouse_id', '=', warehouse_id)]")
    adjustment_location_id = fields.Many2one('stock.location', string='Adjustment Location', tracking=True,
                                             required=True)
    company_id = fields.Many2one('res.company', string='Company', tracking=True,
                                 default=lambda self: self.env.company)
    user_id = fields.Many2one('res.users', string='User', tracking=True, default=lambda self: self.env.user)
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirm'), ('done', 'Done'), ('cancel', 'Cancel')],
                             default='draft', string='Status')
    line_ids = fields.One2many('material.consumption.line', 'consumption_id',
                               string="Material Consumption Lines")
    picking_id = fields.Many2one('stock.picking', string='Stock Picking', readonly=True)
    picking_ids = fields.One2many('stock.picking', 'material_consumption_id', string='Transfers')
    picking_count = fields.Integer(compute='_compute_picking_count', string='Transfers')

    @api.depends('picking_ids')
    def _compute_picking_count(self):
        for rec in self:
            rec.picking_count = len(rec.picking_ids) if rec.picking_ids else 0

    def action_view_picking(self):
        self.ensure_one()
        return {
            'name': 'Transfers',
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', self.picking_ids.ids)]
        }

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('material.consumption') or _('New')
        return super(MaterialConsumption, self).create(vals)

    def button_cancel(self):
        for rec in self:
            rec.state = 'cancel'

    def button_confirm(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'confirm'

    def button_consumption(self):
        inventory_location = self.adjustment_location_id
        if not self.date:
            raise UserError(_("Please select a date!"))

        for line in self.line_ids:
            consumption_qty = line.quantity

            move_lines = [(0, 0, {
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_qty': consumption_qty,
                'quantity': consumption_qty,
                'location_id': self.location_id.id,
                'location_dest_id': inventory_location.id,
                'material_consumption_id': self.id
            })]

            picking_vals = {
                'move_ids_without_package': move_lines,
                'location_id': self.location_id.id,
                'location_dest_id': inventory_location.id,
                'picking_type_id': self.env['stock.picking.type'].sudo().search(
                    [('code', '=', 'internal'), ('warehouse_id', '=', self.location_id.warehouse_id.id)],
                    limit=1).id,
                'origin': self.name,
                'scheduled_date': self.date,
                'material_consumption_id': self.id
            }

            picking = self.env['stock.picking'].sudo().create(picking_vals)
            picking.sudo().button_validate()

            # self.picking_id = picking.id
            self.sudo().write({'state': 'done'})

        self.action_post_journal_entry()

    def action_post_journal_entry(self):
        self.ensure_one()

        for line in self.line_ids:
            product = line.product_id
            product_category = product.categ_id

            analytic_account = self.warehouse_id.analytic_account_id

            if (
                    product.type == 'product'
                    and product.standard_price > 0
                    and product_category.property_cost_method == 'average'
                    and product_category.property_valuation == 'real_time'
            ):
                amount = product.standard_price * line.quantity
                accounts_data = product.product_tmpl_id.get_product_accounts()
                location = self.adjustment_location_id
                if location.valuation_in_account_id:
                    account = location.valuation_in_account_id
                else:
                    account = accounts_data['stock_output']
                expense_account = product.property_account_expense_id or product.categ_id.property_account_expense_categ_id

                journal_entry_vals = {
                    'date': self.date,
                    'ref': f"{self.name} - {product.name}",
                    'company_id': self.env.company.id,
                    'journal_id': self.env['account.journal'].sudo().search(
                        [('code', '=', 'STJ'), ('company_id', '=', self.env.company.id), ('type', '=', 'general')],
                        limit=1).id,
                    'line_ids': [
                        (0, 0, {
                            'account_id': expense_account.id,
                            'name': f"Inventory Adjustment for {self.name} - {product.name}",
                            'debit': amount,
                            'credit': 0.0,
                             **({'analytic_distribution': {analytic_account.id: 100}} if analytic_account else {})
                        }),
                        (0, 0, {
                            'account_id': account.id,
                            'name': f"Inventory Adjustment for {self.name} - {product.name}",
                            'debit': 0.0,
                            'credit': amount,
                             **({'analytic_distribution': {analytic_account.id: 100}} if analytic_account else {})
                        }),
                    ],
                }

                move = self.env['account.move'].sudo().create(journal_entry_vals)
                move.action_post()


class MaterialConsumptionLine(models.Model):
    _name = 'material.consumption.line'
    _description = 'Material Consumption Line'

    product_id = fields.Many2one('product.product', string='Product', tracking=True)
    uom_id = fields.Many2one('uom.uom', related='product_id.uom_id', string='UoM')
    quantity = fields.Float(string='Consumption Quantity', tracking=True, required=True)
    consumption_id = fields.Many2one('material.consumption', string='Consumption')
