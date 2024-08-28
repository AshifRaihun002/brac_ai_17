from odoo import api, fields, models, _
from odoo.exceptions import UserError


class RawMaterialAdjustment(models.Model):
    _name = 'raw.material.adjustment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Raw Material Adjustment'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    from_date = fields.Date(string="From Date", required=True, tracking=True)
    to_date = fields.Date(string="To Date", required=True, tracking=True)
    is_adjusted = fields.Boolean(string="Is Adjusted", readonly=True, default=False)
    raw_material_adjustment_line_ids = fields.One2many('raw.material.adjustment.line', 'raw_material_adjustment_id',
                                                       string="Raw Material Adjustment Lines")

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('raw.material.adjustment') or 'New'
        return super(RawMaterialAdjustment, self).create(vals)

    def button_adjustment_raw_material(self):
        for line in self.raw_material_adjustment_line_ids:
            product_qty = self.env['stock.quant'].sudo().search(
                [('product_id', '=', line.product_id.id), ('location_id', '=', line.location_id.id)]).quantity

            if product_qty < line.quantity:
                raise UserError(_("Not enough quantity for the product %s in location %s') % "
                                  "(line.product_id.display_name, self.location_id.display_name"))

            self.env['stock.quant'].search([
                ('product_id', '=', line.product_id.id),
                ('location_id', '=', line.location_id.id)
            ]).sudo().write({
                'quantity': line.quantity
            })

        self.is_adjusted = True


class RawMaterialAdjustmentLine(models.Model):
    _name = 'raw.material.adjustment.line'
    _description = 'Raw Material Adjustment Line'

    raw_material_adjustment_id = fields.Many2one('raw.material.adjustment', string="Raw Material Adjustment")
    product_id = fields.Many2one('product.product', string="Product")
    quantity = fields.Integer(string="Adjusted Quantity")
    uom_id = fields.Many2one('uom.uom', related="product_id.uom_id", string="UoM")
    location_id = fields.Many2one('stock.location', string="Location", domain="[('usage', '=', 'internal')]")
    user_id = fields.Many2one('res.users', string="User", default=lambda self: self.env.user)
    on_hand_qty = fields.Float(string="On Hand Quantity", compute="_compute_on_hand_qty")

    @api.depends('location_id')
    def _compute_on_hand_qty(self):
        for line in self:
            product_qty = self.env['stock.quant'].sudo().search(
                [('product_id', '=', line.product_id.id), ('location_id', '=', line.location_id.id)]).quantity
            line.on_hand_qty = product_qty
