from odoo import api, fields, models, _
from odoo.exceptions import UserError


class EvaporationLoss(models.Model):
    _name = 'evaporation.loss'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Location wise Evaporation Loss'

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
    is_evaporation_loss_done = fields.Boolean(string='Evaporation Loss Done', default=False)
    picking_id = fields.Many2one('stock.picking', string='Picking Ref')
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirm')], default='draft', string='Status',
                             tracking=True)
    on_hand_quantity = fields.Float(string='On Hand Quantity', compute='_compute_on_hand_quantity', store=True)
    evaporation_loss = fields.Float(string='Evaporation Loss', compute='_compute_evaporation_loss', store=True)
    location_domain_ids = fields.Many2many('stock.location', compute='_compute_location_domain_ids')

    @api.depends('quantity', 'on_hand_quantity')
    def _compute_evaporation_loss(self):
        for rec in self:
            if rec.quantity and rec.on_hand_quantity:
                rec.evaporation_loss = rec.on_hand_quantity - rec.quantity

    @api.depends('location_id', 'product_id')
    def _compute_on_hand_quantity(self):
        for rec in self:
            if rec.location_id and rec.product_id:
                rec.on_hand_quantity = self.env['stock.quant'].sudo().search(
                    [('product_id', '=', rec.product_id.id), ('location_id', '=', rec.location_id.id)]).quantity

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
            if rec.state == 'draft':
                rec.state = 'confirm'

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('evaporation.loss') or 'New'
        return super(EvaporationLoss, self).create(vals)

    def button_evaporation_loss(self):
        self.ensure_one()
        warehouse = self.location_id.warehouse_id

        product_qty = self.env['stock.quant'].sudo().search(
            [('product_id', '=', self.product_id.id), ('location_id', '=', self.location_id.id)]).quantity

        if product_qty < self.quantity:
            raise UserError(_("Not enough quantity for the product!"))

        new_qty = self.quantity
        quantity_diff = product_qty - new_qty

        picking_vals = {
            'origin': self.name,
            'location_id': self.location_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search([('usage', '=', 'inventory'),
                                                                          ('scrap_location', '=', False)], limit=1).id,
            'picking_type_id': self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'internal'), ('warehouse_id', '=', warehouse.id)], limit=1).id,
            'scheduled_date': fields.Date.context_today(self),
            'move_ids_without_package': [(0, 0, {
                'name': self.product_id.name,
                'product_id': self.product_id.id,
                'quantity': quantity_diff,
                'product_uom_qty': quantity_diff,
                'location_id': self.location_id.id,
                'location_dest_id': self.env['stock.location'].sudo().search([('usage', '=', 'inventory'),
                                                                              ('scrap_location', '=', False)],
                                                                             limit=1).id})]
        }

        picking = self.env['stock.picking'].sudo().create(picking_vals)
        picking.evaporation_loss_id = self.id

        picking.sudo().button_validate()

        self.picking_id = picking.id
        self.is_evaporation_loss_done = True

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
