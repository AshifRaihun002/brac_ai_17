# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from datetime import timedelta
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.tools.misc import groupby as tools_groupby


class RentalOrderLine(models.Model):
    _inherit = 'sale.order.line'


    delivered_lot_ids =  fields.Many2many('stock.lot', 'brac_sale_reserved_lot_rel', domain="[('product_id','=',product_id)]", copy=False)