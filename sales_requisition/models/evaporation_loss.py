from odoo import api, fields, models, _
from odoo.exceptions import UserError


class EvaporationLoss(models.Model):
    _name = 'evaporation.loss'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Location wise Evaporation Loss'
    _order = 'id desc'

    name = fields.Char(string="Reference", default='New', required=True, copy=False, readonly=True)
    type = fields.Selection([('vie', 'VIE Loss'), ('da', 'DA Loss'), ('asc', 'ASC Loss')], string='Type',
                            tracking=True)
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', tracking=True)
    asc_warehouse_id = fields.Many2one('stock.warehouse', related='asc_id.warehouse_id',
                                       string="ASC Warehouse", store=True)
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse', tracking=True)
    location_id = fields.Many2one('stock.location', string='Location', tracking=True,
                                  domain="[('id', 'in', location_domain_ids)]")
    date = fields.Date(string='Date', tracking=True)
    product_id = fields.Many2one('product.product', string='Product', tracking=True)
    uom_id = fields.Many2one('uom.uom', related='product_id.uom_id', string='Unit of Measure')
    quantity = fields.Float(string='Balance', tracking=True)
    reserved_quantity = fields.Float(string='Reserved Quantity', tracking=True, compute="_compute_reserved_quantity",
                                     store=True)
    is_evaporation_loss_done = fields.Boolean(string='Evaporation Loss Done', default=False)
    picking_id = fields.Many2one('stock.picking', string='Picking Ref')
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirm')], default='draft', string='Status',
                             tracking=True)
    on_hand_quantity = fields.Float(string='On Hand Quantity', compute='_compute_on_hand_quantity', store=True)
    evaporation_loss = fields.Float(string='Evaporation Loss', compute='_compute_evaporation_loss', store=True)
    location_domain_ids = fields.Many2many('stock.location', compute='_compute_location_domain_ids')
    consumption_qty = fields.Float(string='Consumption Quantity', tracking=True)
    adjustment_location_id = fields.Many2one('stock.location', string='Adjustment Location', tracking=True,
                                             default=lambda self: self.env['stock.location'].sudo().search([('is_ln2_adjustment_location', '=', True)], limit=1))
    evaporation_loss_percentage = fields.Float(string='Evaporation Loss (%)', tracking=True,
                                               compute='_compute_evaporation_loss_percentage', store=True)

    @api.depends('evaporation_loss', 'on_hand_quantity')
    def _compute_evaporation_loss_percentage(self):
        for rec in self:
            if rec.on_hand_quantity and rec.evaporation_loss:
                if rec.on_hand_quantity > 0:
                    rec.evaporation_loss_percentage = (rec.evaporation_loss / rec.on_hand_quantity) * 100
                else:
                    rec.evaporation_loss_percentage = 0
            else:
                rec.evaporation_loss_percentage = 0

    def button_compute_on_hand_quantity(self):
        for rec in self:
            quant_on_hand = self.env['stock.quant'].sudo().search(
                [('product_id', '=', rec.product_id.id), ('location_id', '=', rec.location_id.id)])
            on_hand_quantity = sum(quant_on_hand.mapped('quantity'))

            reserve_on_hand = self.env['stock.quant'].sudo().search(
                [('product_id', '=', rec.product_id.id), ('location_id', '=', rec.location_id.id)])
            reserved_quantity = sum(reserve_on_hand.mapped('reserved_quantity'))

            rec.on_hand_quantity = on_hand_quantity
            rec.reserved_quantity = reserved_quantity

    @api.constrains('quantity')
    def _check_balance(self):
        for rec in self:
            actual_on_hand_quantity = rec.on_hand_quantity - rec.reserved_quantity
            if rec.quantity > actual_on_hand_quantity:
                raise UserError(_("Balance must be less than or equal to the Actual On Hand Quantity: %s" % actual_on_hand_quantity))

    @api.depends('quantity', 'on_hand_quantity', 'consumption_qty', 'reserved_quantity')
    def _compute_evaporation_loss(self):
        for rec in self:
            if rec.quantity or rec.on_hand_quantity or rec.consumption_qty or rec.reserved_quantity:
                rec.evaporation_loss = rec.on_hand_quantity - rec.quantity - rec.consumption_qty - rec.reserved_quantity
            else:
                rec.evaporation_loss = 0

    @api.depends('location_id', 'product_id')
    def _compute_on_hand_quantity(self):
        for rec in self:
            if rec.location_id and rec.product_id:
                quant = self.env['stock.quant'].sudo().search(
                    [('product_id', '=', rec.product_id.id), ('location_id', '=', rec.location_id.id)])
                rec.on_hand_quantity = sum(quant.mapped('quantity'))
            else:
                rec.on_hand_quantity = 0

    @api.depends('location_id', 'product_id')
    def _compute_reserved_quantity(self):
        for rec in self:
            if rec.location_id and rec.product_id:
                quant = self.env['stock.quant'].sudo().search(
                    [('product_id', '=', rec.product_id.id), ('location_id', '=', rec.location_id.id)])
                rec.reserved_quantity = sum(quant.mapped('reserved_quantity'))
            else:
                rec.reserved_quantity = 0

    @api.depends('asc_warehouse_id', 'warehouse_id')
    def _compute_location_domain_ids(self):
        for rec in self:
            if self.env.context.get('default_type') == 'asc':
                rec.location_domain_ids = self.env['stock.location'].sudo().search([('usage', '=', 'internal'),
                                                                                    ('warehouse_id', '=', rec.asc_warehouse_id.id)]).ids
            else:
                rec.location_domain_ids = self.env['stock.location'].sudo().search([('usage', '=', 'internal'),
                                                                                    ('warehouse_id', '=', rec.warehouse_id.id)]).ids

    def button_confirm(self):
        for rec in self:
            rec.state = 'confirm'

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('evaporation.loss') or 'New'
        return super(EvaporationLoss, self).create(vals)

    def button_evaporation_loss(self):
        self.ensure_one()
        warehouse = self.location_id.warehouse_id

        quant = self.env['stock.quant'].sudo().search(
            [('product_id', '=', self.product_id.id), ('location_id', '=', self.location_id.id)])

        product_qty = sum(quant.mapped('quantity'))

        if product_qty < self.quantity:
            raise UserError(_("Not enough quantity for the product!"))

        if self.on_hand_quantity > product_qty:
            raise UserError(_("Please re-compute the On Hand Quantity!"))

        evaporation_loss = self.evaporation_loss

        picking_vals = {
            'origin': self.name,
            'location_id': self.location_id.id,
            'location_dest_id': self.adjustment_location_id.id,
            'picking_type_id': self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'internal'), ('warehouse_id', '=', warehouse.id)], limit=1).id,
            'scheduled_date': fields.Date.context_today(self),
            'move_ids_without_package': [(0, 0, {
                'name': self.product_id.name,
                'product_id': self.product_id.id,
                'quantity': evaporation_loss,
                'product_uom_qty': evaporation_loss,
                'location_id': self.location_id.id,
                'evaporation_loss_id': self.id,
                'location_dest_id': self.adjustment_location_id.id})]
        }

        picking = self.env['stock.picking'].sudo().create(picking_vals)
        picking.evaporation_loss_id = self.id

        picking.sudo().button_validate()

        self.picking_id = picking.id
        self.is_evaporation_loss_done = True
        if self.consumption_qty:
            self._create_material_consumption(self.consumption_qty)
        self.action_post_journal_entry()

    def _create_material_consumption(self, consumption_qty):
        """
        Creates a Material Consumption record for the given quantity.
        """
        material_consumption_vals = {
            'date': self.date,
            'warehouse_id': self.location_id.warehouse_id.id,
            'location_id': self.location_id.id,
            'adjustment_location_id': self.adjustment_location_id.id,
            'line_ids': [(0, 0, {
                'product_id': self.product_id.id,
                'quantity': consumption_qty
            })]
        }

        material_consumption = self.env['material.consumption'].sudo().create(material_consumption_vals)
        material_consumption.button_confirm()
        material_consumption.button_consumption()

    def action_view_stock_picking(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Stock Picking',
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'domain': [('evaporation_loss_id', '=', self.id)],
            'context': dict(self._context),
        }

    def action_post_journal_entry(self):
        self.ensure_one()

        product = self.product_id
        product_category = product.categ_id

        if self.asc_warehouse_id:
            warehouse = self.asc_warehouse_id
        else:
            warehouse = self.warehouse_id

        analytic_account = warehouse.analytic_account_id

        # Check product and category constraints
        if (
                product.type == 'product'  # Storable
                and product.standard_price > 0  # Cost Price > 0
                and product_category.property_cost_method == 'average'  # Cost Method = AVCO
                and product_category.property_valuation == 'real_time'  # Valuation = Automated
        ):
            amount = product.standard_price * self.evaporation_loss  # Cost Price * Quantity
            accounts_data = product.product_tmpl_id.get_product_accounts()
            location = self.adjustment_location_id
            if location.valuation_in_account_id:
                account = location.valuation_in_account_id
            else:
                account = accounts_data['stock_output']
            expense_account = product.property_account_expense_id or product.categ_id.property_account_expense_categ_id

            # Create Journal Entry
            journal_entry_vals = {
                'date': fields.Date.context_today(self),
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
            move.action_post()  # Post the journal entry
