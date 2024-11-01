import json
import logging

from odoo import api, fields, models, _
from odoo.tools import float_compare


class SaleOrder(models.Model):
    _inherit = "sale.order"

    aisp_id = fields.Char(string='AISP ID', related='partner_id.aisp_id')

    @api.depends('user_id', 'company_id', 'asc_id', 'partner_id')
    def _compute_warehouse_id(self):
        res = super()._compute_warehouse_id()
        for order in self:
            if order.asc_id:
                order.warehouse_id = order.asc_id.warehouse_id
        return res
