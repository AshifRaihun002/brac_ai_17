# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models,api

SPLIT_METHOD = [

    ('by_quantity', 'By Quantity'),
]

class MrpBomCosting(models.Model):
    _inherit = 'mrp.bom'

    cost_lines = fields.One2many(
        'bom.landed.cost.lines', 'cost_id', 'Cost Lines',
        copy=True)
    total_additional_cost = fields.Float(compute='_compute_total_additional_cost')

    def _compute_total_additional_cost(self):
        for rec in self:
            rec.total_additional_cost = sum(line.price_unit for line in rec.cost_lines)



class BoMLandedCostLine(models.Model):
    _name = 'bom.landed.cost.lines'
    _description = 'BoM Landed Cost Line'

    name = fields.Char('Description')
    cost_id = fields.Many2one(
        'mrp.bom', 'BoM',
        required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', 'Product', required=True)
    price_unit = fields.Monetary('Cost', required=True)
    split_method = fields.Selection(
        SPLIT_METHOD,
        string='Split Method',
        required=True,
        help="By Quantity: Cost will be divided according to product's quantity.\n")
    account_id = fields.Many2one('account.account', 'Account', domain=[('deprecated', '=', False)], required=True)
    currency_id = fields.Many2one('res.currency')

    @api.onchange('product_id')
    def onchange_product_id(self):
        self.name = self.product_id.name or ''
        self.split_method = self.product_id.product_tmpl_id.split_method_landed_cost or self.split_method or 'by_quantity'
        self.price_unit = self.product_id.standard_price or 0.0
        accounts_data = self.product_id.product_tmpl_id.get_product_accounts()
        self.account_id = self.product_id.overhead_suspense_account_id if self.product_id.overhead_suspense_account_id else False




