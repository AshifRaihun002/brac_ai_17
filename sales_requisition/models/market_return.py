from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

import logging

_logger = logging.getLogger(__name__)


class MarketReturn(models.Model):
    _name = 'market.return'
    _description = 'Market Return'

    name = fields.Char(string='Name', required=True, readonly=True)

    market_return_lines = fields.One2many('market.return.line', 'market_return_id',
                                          string='Market Return Lines')
    distribution_id = fields.Many2one('transfer.distribution', string='Delivery')
    quantity = fields.Float(compute='_compute_quantity', store=True)
    return_type = fields.Selection([('low_storage', 'Low Storage'), ('improper_packaging', 'Improper Packaging')],
                                   string='Return Type')
    date = fields.Datetime(default=fields.Datetime.now())
    from_location_id = fields.Many2one('stock.location', string='From Location',
                                       related='distribution_id.source_location')
    to_location_id = fields.Many2one('stock.location', string='To Location',
                                     related='distribution_id.destination_location')
    reason = fields.Text(string='Reason')
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', related='distribution_id.asc_id',
                             readonly=True)

    def action_cancel(self):
        self.state = 'canceled'

    @api.depends('market_return_lines.quantity')
    def _compute_quantity(self):
        for rec in self:
            rec.quantity = sum(rec.market_return_lines.mapped('quantity'))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('market.return') or 'New'
        return super(MarketReturn, self).create(vals)


class MarketReturnLine(models.Model):
    _name = 'market.return.line'
    _description = 'Market Return Line'

    market_return_id = fields.Many2one('market.return', string='Market Return')
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Quantity')
    product_uom = fields.Many2one('uom.uom', related='product_id.uom_id', string='UoM')
