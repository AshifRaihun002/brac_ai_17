# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from datetime import timedelta
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools.misc import groupby as tools_groupby
from math import gcd
from functools import reduce


class BracOrderLine(models.Model):
    _inherit = 'sale.order.line'

    # delivered_lot_ids =  fields.Many2many('stock.lot', 'brac_sale_reserved_lot_rel', domain="[('product_id','=',product_id)]", copy=False)
    is_ratio_done = fields.Boolean(string="Is ratio done", default=False)
    is_free_product = fields.Boolean(string='Is Free Product', default=False)
    is_bullstation_sale = fields.Boolean(related='order_id.is_bullstation_sale', string='Is Bullstation Sale',
                                         store=True)
    bullstation_product_ids = fields.Binary(string='Product IDs', compute='_compute_product_ids')
    bull_station_id = fields.Many2one('bull.station', related='order_id.bull_station_id', store=True,
                                      string='Bull Station')

    def _prepare_invoice_line(self, **optional_values):
        res = super()._prepare_invoice_line(**optional_values)
        if self.is_bullstation_sale:
            res.update(
                {
                    'is_bullstation_sale': self.is_bullstation_sale,
                    'bull_station_id': self.order_id.bull_station_id.id,
                    'analytic_distribution': {self.order_id.bull_station_id.analytic_account_id.id: 100}
                }
            )
        return res

    @api.depends('is_bullstation_sale')
    def _compute_product_ids(self):
        for line in self:
            if line.is_bullstation_sale:
                line.bullstation_product_ids = self.env['product.template'].search([]).ids
            else:
                line.bullstation_product_ids = self.env['product.template'].search([('sale_ok', '=', True)]).ids


class BracOrder(models.Model):
    _inherit = 'sale.order'

    def _apply_promotion(self):
        # Iterate through promotions to check the conditions
        promotions = self.env['product.promotion'].search([])

        for order in self:
            for promotion in promotions:
                # Check if the main product is in the order with the required quantity
                for line in order.order_line:
                    if line.product_id.id == promotion.main_product_id.id and line.product_uom_qty >= promotion.required_quantity:
                        # Apply all free products defined in the promotion
                        for promo_line in promotion.promotion_products:
                            # Check if the free product is already added to avoid duplication
                            existing_free_line = order.order_line.filtered(
                                lambda l: l.product_id.id == promo_line.product_id.id and l.is_free_product)
                            if not existing_free_line:
                                # Add the free product to the order
                                self.env['sale.order.line'].create({
                                    'order_id': order.id,
                                    'product_id': promo_line.product_id.id,
                                    'product_uom_qty': promo_line.free_quantity * line.product_uom_qty,
                                    'price_unit': 0.0,
                                    'is_free_product': True,
                                })
                            else:
                                existing_free_line.write({
                                    'product_uom_qty': existing_free_line.product_uom_qty + (
                                            promo_line.free_quantity * line.product_uom_qty),

                                })

    def simplify_ratio(self, *args):
        """Simplify the ratio for any number of input values, including floats."""
        # Convert floats to a common integer representation
        # Multiply by a factor to eliminate decimal points
        factor = 1
        for arg in args:
            if isinstance(arg, float):
                decimal_places = str(arg).split(".")[1]
                factor *= 10 ** len(decimal_places)

        # Scale the arguments to integer
        scaled_args = [int(arg * factor) for arg in args]

        # Use reduce to apply gcd across all the scaled numbers
        if not scaled_args:
            scaled_args = [0]
        common_divisor = reduce(gcd, scaled_args)

        # Divide all the arguments by the common divisor to simplify the ratio
        return tuple(x // common_divisor if common_divisor != 0 else 0 for x in scaled_args)

    def get_mother_warhouse_info(self, quants):
        mother_warehouse = {}
        quants = quants.sudo()

        for quant in quants:
            warehouse_id = quant.lot_id.animal_id.bull_station_id.warehouse_id.id
            # if not warehouse_id:
            #     continue
            available_qty = quant.quantity - quant.reserved_quantity
            if available_qty <= 0:
                continue
            if warehouse_id not in mother_warehouse:
                # Initialize with available quantity and list of quant_ids
                mother_warehouse[warehouse_id] = {
                    'total': available_qty,
                    'quant_id': [quant.id],  # Store as a list
                    'ration_move': 0,  # Initialize ration_move
                    'final_move': 0  # Initialize final_move
                }
            else:
                # Update the total available quantity and append to the quant_id list
                mother_warehouse[warehouse_id]['total'] += available_qty
                mother_warehouse[warehouse_id]['quant_id'].append(quant.id)

        # Step 2: Calculate total available quantity
        total_available_quantity = sum(data['total'] for data in mother_warehouse.values())

        # Step 3: Calculate ration_move for each warehouse and assign to mother_warehouse
        # T = self.product_uom_qty  # Total quantity you want to distribute

        ratios = [data['total'] for data in mother_warehouse.values()]
        final_ratio = self.simplify_ratio(*ratios)

        for idx, (warehouse_id, data) in enumerate(mother_warehouse.items()):
            # Calculate P_i based on the formula
            mother_warehouse[warehouse_id]['final_move'] = final_ratio[idx]

        return mother_warehouse

    def _create_sale_order_lines(self, line_id):
        """Distribute the sale order line quantity between product variants based on stock ratio."""
        vals_list = []

        # Search for product variants associated with the product template
        product_variants = self.env['product.product'].search([
            ('product_tmpl_id', '=', line_id.product_id.product_tmpl_id.id)
        ])

        mother_warehouse = {}

        for variant in product_variants:
            # Gather stock for each variant separately
            quants = self.env['stock.quant']._gather(
                variant,  # Only gather stock for the current variant
                self.warehouse_id.lot_stock_id,
                strict=False
            ).filtered(lambda q: q.quantity - q.reserved_quantity > 0)

            if not quants:
                continue  # If no available stock for this variant, skip

            # Process stock for this variant using the same logic
            variant_mother_warehouse = self.get_mother_warhouse_info(quants)

            # Merge the mother_warehouse data
            for warehouse_id, data in variant_mother_warehouse.items():
                if warehouse_id not in mother_warehouse:
                    mother_warehouse[warehouse_id] = data
                else:
                    mother_warehouse[warehouse_id]['total'] += data['total']
                    mother_warehouse[warehouse_id]['quant_id'].extend(data['quant_id'])

        # If no stock found, raise an error
        if not mother_warehouse:
            raise UserError(
                _(f"No available stock for the product({line_id.product_id.product_tmpl_id.name}) variants in the source warehouse."))

        # Step 4: Calculate final_ration_move and distribute the quantity accordingly
        ratio_sum = sum(warehouse['total'] for warehouse in mother_warehouse.values())
        total_product_qty = line_id.product_uom_qty
        if ratio_sum < total_product_qty:
            raise UserError(
                _(f"No available stock for the product({line_id.product_id.product_tmpl_id.name}) variants in the source warehouse."))
        reminder_product_qty = total_product_qty
        for warehouse_id, warehouse in mother_warehouse.items():
            # Calculate the quantity to allocate for this warehouse based on stock ratio

            need_to_move = (warehouse['total'] * total_product_qty) / ratio_sum

            if (reminder_product_qty - round(need_to_move)) < 0:
                need_to_move = reminder_product_qty
            else:
                need_to_move = round(need_to_move)

            # Get the first quant in the list (ensure the list isn't empty)
            first_quant = self.env['stock.quant'].browse(warehouse['quant_id'][0]) if warehouse['quant_id'] else None

            if not first_quant or not first_quant.lot_id:
                raise UserError(_("No valid quant or lot found for the selected warehouse."))

            if need_to_move <= 0:
                if need_to_move == 0 and line_id.product_id.id == first_quant.lot_id.product_id.id:
                    line_id.write({'product_uom_qty': round(need_to_move),
                                   "is_ratio_done": True})
                continue

            # Search for an existing sale order line for this product, order, and warehouse
            existing_order_line = self.env['sale.order.line'].search([
                ('order_id', '=', self.id),
                ('product_id', '=', first_quant.lot_id.product_id.id),
                # Add other conditions if necessary, e.g., lot_id if you're dealing with lots:
                # ('lot_id', '=', first_quant.lot_id.id)
            ], limit=1)

            if round(need_to_move) <= 0:  # This is for handling after rounding if order line is 0
                if existing_order_line.product_uom_qty > 0:
                    existing_order_line.write({
                        'product_uom_qty': round(need_to_move),
                        "is_ratio_done": True
                    })
                    reminder_product_qty -= round(need_to_move)

                continue
            if existing_order_line:
                # Update the existing line's quantity by adding the new quantity
                existing_order_line.write({
                    'product_uom_qty': round(need_to_move),
                    # You can update other fields like price, discount, etc. if needed
                    # 'price_unit': self.price_unit,  # For example, if you want to update the price
                    "is_ratio_done": True
                })
            else:
                # Create a new sales order line
                order_line_vals = {
                    'order_id': self.id,
                    'product_id': first_quant.lot_id.product_id.id,  # Access product_id from the first quant's lot
                    'product_uom_qty': round(need_to_move),  # Set the allocated quantity
                    'product_uom': line_id.product_uom.id,
                    'is_ratio_done': True
                    # Keep the price the same for simplicity, adjust if needed
                }
                if len(mother_warehouse) <= 1:
                    line_id.unlink()
                vals_list.append(order_line_vals)
            reminder_product_qty -= round(need_to_move)

        # After looping through the quants, create new sale order lines if any exist in vals_list
        if vals_list:
            self.env['sale.order.line'].create(vals_list)

        if reminder_product_qty > 0:
            existing_order_line = self.env['sale.order.line'].search([
                ('order_id', '=', self.id),
                ('product_template_id', '=', line_id.product_template_id.id),
                # Add other conditions if necessary, e.g., lot_id if you're dealing with lots:
                # ('lot_id', '=', first_quant.lot_id.id)
            ])
            if reminder_product_qty != total_product_qty:
                for line in existing_order_line:
                    qty_available = line.product_id.with_context(
                        warehouse=self.warehouse_id.id
                    ).qty_available

                    if qty_available > reminder_product_qty:
                        line.write({
                            'product_uom_qty': line.product_uom_qty + reminder_product_qty,
                            # You can update other fields like price, discount, etc. if needed
                            # 'price_unit': self.price_unit,  # For example, if you want to update the price
                            "is_ratio_done": True
                        })
                        break
            # This for Qty 1 handle
            if reminder_product_qty == 1 and total_product_qty == 1:
                for line in existing_order_line:
                    qty_available = line.product_id.with_context(
                        warehouse=self.warehouse_id.id
                    ).qty_available

                    if qty_available > reminder_product_qty:
                        line.write({
                            'product_uom_qty': reminder_product_qty,
                            # You can update other fields like price, discount, etc. if needed
                            # 'price_unit': self.price_unit,  # For example, if you want to update the price
                            "is_ratio_done": True
                        })
                        break

    def action_confirm(self):
        for rec in self:
            sol_ids = rec.order_line.filtered(lambda l: l.product_id.is_eligible_jss and len(
                l.product_template_id.product_variant_ids) and l.product_id.tracking != 'none')
            for sol_id in sol_ids:
                if not sol_id.is_ratio_done:
                    rec._create_sale_order_lines(sol_id)

            rec._apply_promotion()
            zero_qty_sol_ids = rec.order_line.filtered(
                lambda l: l.product_id.is_eligible_jss and l.product_uom_qty <= 0 and len(
                    l.product_template_id.product_variant_ids))
            if zero_qty_sol_ids:
                zero_qty_sol_ids.unlink()

            rec._check_stock_availability()

        return super().action_confirm()

    def _check_stock_availability(self):
        """Checks stock availability for the sale order."""
        for order in self:
            for line in order.order_line:
                if line.product_id.type == 'product':  # Only check stockable products
                    available_qty = line.product_id.with_context(
                        warehouse=order.warehouse_id.id
                    ).qty_available
                    if line.product_uom_qty > available_qty:
                        raise ValidationError(_(
                            "Not enough stock available for product '%s'. "
                            "Available: %s, Required: %s."
                        ) % (line.product_id.name, available_qty, line.product_uom_qty))

    # def _create_invoices(self, grouped=False, final=False):
    #     """Override to check stock before creating invoices."""
    #     self._check_stock_availability()  # Validate stock before generating invoice
    #     return super(BracOrder, self)._create_invoices(grouped=grouped, final=final)

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        if self.bull_station_id:
            invoice_vals.update({
                'bill_bull_station_id': self.bull_station_id.id,
            })
        return invoice_vals