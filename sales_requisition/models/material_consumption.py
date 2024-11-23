from odoo import models, fields, api, _


class MaterialConsumption(models.Model):
    _name = 'material.consumption'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Material Consumption'

    name = fields.Char(string="Reference", default='New', required=True, copy=False, readonly=True)
    date = fields.Date(string='Date', tracking=True)
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse', tracking=True, required=True)
    location_id = fields.Many2one('stock.location', string='Location', tracking=True, required=True,
                                  domain="[('usage', '=', 'internal'), ('warehouse_id', '=', warehouse_id)]")
    company_id = fields.Many2one('res.company', string='Company', tracking=True,
                                 default=lambda self: self.env.company)
    user_id = fields.Many2one('res.users', string='User', tracking=True, default=lambda self: self.env.user)
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirm'), ('done', 'Done'), ('cancel', 'Cancel')],
                             default='draft', string='Status')
    line_ids = fields.One2many('material.consumption.line', 'consumption_id',
                               string="Material Consumption Lines")
    picking_id = fields.Many2one('stock.picking', string='Stock Picking', readonly=True)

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
        inventory_location = self.env['stock.location'].sudo().search(
            [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1)

        for line in self.line_ids:
            consumption_qty = line.quantity

            move_lines = [(0, 0, {
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_qty': consumption_qty,
                'quantity': consumption_qty,
                'location_id': self.location_id.id,
                'location_dest_id': inventory_location.id
            })]

            picking_vals = {
                'move_ids_without_package': move_lines,
                'location_id': self.location_id.id,
                'location_dest_id': inventory_location.id,
                'picking_type_id': self.env['stock.picking.type'].sudo().search(
                    [('code', '=', 'internal'), ('warehouse_id', '=', self.location_id.warehouse_id.id)],
                    limit=1).id,
                'origin': self.name,
                'scheduled_date': fields.Date.context_today(self),
            }

            picking = self.env['stock.picking'].sudo().create(picking_vals)
            picking.sudo().button_validate()

            self.picking_id = picking.id
            self.sudo().write({'state': 'done'})


class MaterialConsumptionLine(models.Model):
    _name = 'material.consumption.line'
    _description = 'Material Consumption Line'

    product_id = fields.Many2one('product.product', string='Product', tracking=True)
    uom_id = fields.Many2one('uom.uom', related='product_id.uom_id', string='UoM')
    quantity = fields.Float(string='Consumption Quantity', tracking=True, required=True)
    consumption_id = fields.Many2one('material.consumption', string='Consumption')
