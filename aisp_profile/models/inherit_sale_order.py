import json
import logging

from odoo import api, fields, models, _
from odoo.tools import float_compare


class SaleOrder(models.Model):
    _inherit = "sale.order"

    aisp_id = fields.Char(string='AISP ID', related='partner_id.aisp_id', store=True)
    has_edit_permission = fields.Boolean(string='Has edit permission', compute='_has_edit_permission')

    @api.depends('user_id', 'company_id', 'asc_id', 'partner_id')
    def _compute_warehouse_id(self):
        res = super()._compute_warehouse_id()
        for order in self:
            if order.asc_id:
                order.warehouse_id = order.asc_id.warehouse_id
        return res

    def _has_edit_permission(self):
        for order in self:
            order.has_edit_permission = order.env.user.user_has_groups('aisp_profile.group_sale_edit')


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    has_edit_permission = fields.Boolean(string='Has edit permission', related='order_id.has_edit_permission')
    product_uom_qty = fields.Float(
        string="Quantity",
        compute='_compute_product_uom_qty',
        digits=(16, 0), default=1.0,
        store=True, readonly=False, required=True, precompute=True)
