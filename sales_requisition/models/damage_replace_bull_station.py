from odoo import models, fields, api, _
from odoo.exceptions import UserError

import logging

_logger = logging.getLogger(__name__)


class DamageReplacementToBull(models.Model):
    _name = 'damage.replacement.to.bull'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Damage Replacement to Bull Station'

    name = fields.Char(string='Name', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    date = fields.Date(string='Date', required=True, default=fields.Date.context_today)
    damage_replacement_id = fields.Many2one('damage.replacement.request', string='Damage Replacement')
    from_location_id = fields.Many2one('stock.location', string='From Location', required=True)
    to_location_id = fields.Many2one('stock.location', string='To Location', required=True)
    responsible_user_id = fields.Many2one('res.users', string='Responsible User', readonly=True,
                                          default=lambda self: self.env.user)
    damage_replacement_to_bull_line_ids = fields.One2many('damage.replacement.to.bull.line',
                                                          'damage_replacement_to_bull_id',
                                                          string='Damage Replacement Lines')
    state = fields.Selection(
        [('draft', 'Draft'), ('confirmed', 'Confirmed'), ('quality_check', 'Quality Checked'), ('done', 'Done'), ('cancelled', 'Cancelled')], string='Status',
        default='draft', copy=False, tracking=True)
    picking_id = fields.Many2one('stock.picking', string='Transfer')

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('damage.replacement.to.bull') or _('New')
        return super(DamageReplacementToBull, self).create(vals)

    def action_confirm(self):
        for rec in self:
            if not rec.damage_replacement_to_bull_line_ids:
                raise UserError(_("Please add lines!"))

            rec.state = 'confirmed'

    def button_quality_check(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Damage Replace Quality',
            'view_mode': 'form',
            'res_model': 'damage.replace.quality',
            'target': 'new',
            'context': {'default_damage_replacement_to_bull_id': self.id}
        }

    def action_cancel(self):
        for rec in self:
            if rec.state in ['draft', 'confirmed']:
                rec.state = 'cancelled'

    def button_done(self):
        self.ensure_one()

        if not self.date:
            raise UserError(_("Please select a date!"))

        damage_lines = self.damage_replacement_to_bull_line_ids.filtered(lambda l: l.damage_quantity > 0)

        if not damage_lines:
            raise UserError(_("No line has damage quantity greater than 0."))

        move_lines = []

        for line in damage_lines:
            move_lines.append((0, 0, {
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_qty': line.damage_quantity,
                'quantity': line.damage_quantity,
                'product_uom': line.product_id.uom_id.id,
                'location_id': self.from_location_id.id,
                'location_dest_id': self.to_location_id.id,
                'damage_replacement_bull_station_id': self.id,
                'damage_replacement_bull_station_line_id': line.id,
            }))

        picking_type = self.env['stock.picking.type'].sudo().search([
            ('code', '=', 'internal'),
            ('warehouse_id', '=', self.from_location_id.warehouse_id.id)
        ], limit=1)

        if not picking_type:
            raise UserError(_("No internal transfer picking type found for the source location's warehouse."))

        picking_vals = {
            'move_ids_without_package': move_lines,
            'location_id': self.from_location_id.id,
            'location_dest_id': self.to_location_id.id,
            'picking_type_id': picking_type.id,
            'origin': self.name,
            'damage_replacement_bull_station_id': self.id,
            'scheduled_date': self.date,
        }

        picking = self.env['stock.picking'].sudo().create(picking_vals)
        picking.sudo().button_validate()

        self.state = 'done'
        self.picking_id = picking.id

        return {
            'name': _('Stock Picking'),
            'view_mode': 'form',
            'res_model': 'stock.picking',
            'type': 'ir.actions.act_window',
            'res_id': picking.id,
            'target': 'current',
        }


class DamageReplacementToBullLine(models.Model):
    _name = 'damage.replacement.to.bull.line'
    _description = 'Damage Replacement to Bull Station Line'

    damage_replacement_to_bull_id = fields.Many2one('damage.replacement.to.bull', string='Damage Replacement to Bull')
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Total Quantity', required=True, default=0.0)
    damage_quantity = fields.Float(string='Damage Quantity', readonly=True, default=0.0)
    good_quantity = fields.Float(string='Good Quantity', default=0.0, compute='_compute_good_quantity', store=True)

    @api.depends('quantity', 'damage_quantity')
    def _compute_good_quantity(self):
        for rec in self:
            if rec.damage_quantity > rec.quantity:
                raise UserError(_("Damage Quantity must be less than or equal to the Quantity: %s" % rec.quantity))

            rec.good_quantity = rec.quantity - rec.damage_quantity


class DamageReplaceQuality(models.TransientModel):
    _name = 'damage.replace.quality'
    _description = 'Damage Replace Quality'

    damage_replacement_to_bull_id = fields.Many2one('damage.replacement.to.bull', string='Damage Replacement to Bull')
    damage_replace_quality_line_ids = fields.One2many('damage.replace.quality.line',
                                                      'damage_replace_quality_id',
                                                      string='Damage Replace Quality Lines')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        damage_replacement_to_bull = self.env['damage.replacement.to.bull'].browse(self.env.context.get('active_id'))
        if not damage_replacement_to_bull:
            return res

        lines = []
        for line in damage_replacement_to_bull.damage_replacement_to_bull_line_ids:
            lines.append((0, 0, {
                'product_id': line.product_id.id,
                'quantity': line.quantity,
            }))

        res["damage_replacement_to_bull_id"] = damage_replacement_to_bull.id
        res["damage_replace_quality_line_ids"] = lines

        return res

    def button_confirm(self):
        for rec in self:
            if not rec.damage_replace_quality_line_ids:
                raise UserError(_("Please add lines to confirm!"))

            product_damage_map = {
                line.product_id.id: line.damage_quantity
                for line in rec.damage_replace_quality_line_ids
            }

            for line in rec.damage_replacement_to_bull_id.damage_replacement_to_bull_line_ids:
                if line.product_id.id in product_damage_map:
                    line.damage_quantity = product_damage_map[line.product_id.id]

            rec.damage_replacement_to_bull_id.state = 'quality_check'

        return {'type': 'ir.actions.act_window_close'}


class DamageReplaceQualityLine(models.TransientModel):
    _name = 'damage.replace.quality.line'
    _description = 'Damage Replace Quality Line'

    damage_replace_quality_id = fields.Many2one('damage.replace.quality', string='Damage Replace Quality')
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Total Quantity', default=0.0)
    damage_quantity = fields.Float(string='Damage Quantity', default=0.0)

    @api.constrains('damage_quantity')
    def _check_damage_quantity(self):
        for rec in self:
            if rec.damage_quantity > rec.quantity:
                raise UserError(_("Damage Quantity must be less than or equal to the Total Quantity"))


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    damage_replacement_bull_station_id = fields.Many2one('damage.replacement.to.bull', string='Damage Replacement to Bull')


class StockMove(models.Model):
    _inherit = 'stock.move'

    damage_replacement_bull_station_id = fields.Many2one('damage.replacement.to.bull', string='Damage Replacement to Bull')
    damage_replacement_bull_station_line_id = fields.Many2one('damage.replacement.to.bull.line', string='Damage Replacement to Bull Line')