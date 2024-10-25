# -*- coding: utf-8 -*-

from odoo import models, fields, api,_
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_is_zero, formatLang, end_of
from math import gcd
from functools import reduce



class BracStockMove(models.Model):
    _inherit = 'stock.move'

    def simplify_ratio(self,*args):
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
        common_divisor = reduce(gcd, scaled_args)

        # Divide all the arguments by the common divisor to simplify the ratio
        return tuple(x // common_divisor for x in scaled_args)


    def get_mother_warhouse_info(self,quants):
        mother_warehouse = {}

        for quant in quants:
            warehouse_id = quant.lot_id.animal_id.bull_station_id.warehouse_id.id
            available_qty = quant.quantity - quant.reserved_quantity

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
        T = self.product_uom_qty  # Total quantity you want to distribute

        ratios = [data['total'] for data in mother_warehouse.values()]
        final_ratio = self.simplify_ratio(*ratios)

        for idx, (warehouse_id, data) in enumerate(mother_warehouse.items()):
            # Calculate P_i based on the formula
            mother_warehouse[warehouse_id]['final_move'] = final_ratio[idx]

        return mother_warehouse

    def _create_move_lines_brac(self):
        """Create new stock move lines, distributing quantity based on quant ratio, and ensuring the exact demand is fulfilled."""
        vals_list = []
        location_dest_id = self.location_dest_id._get_putaway_strategy(self.product_id)
        quants = self.env['stock.quant']._gather(self.product_id, self.location_id, strict=False).filtered(
            lambda p: p.quantity > 0 and p.lot_id is not None)

        if not quants:
            self.picking_id.message_post(body="No available stock for the product in the source location.")
            return vals_list
            # raise UserError(_("No available stock for the product in the source location."))



        # Step 4: Calculate final_ration_move and set the actual move quantity
        # Collect all ration_moves to simplify them together

        # mother_warehouse = self.get_mother_warhouse_info(quants)
        # Calculate the total based on the final simplified ratio
        # ratio_sum = sum(warehouse['final_move'] for warehouse in mother_warehouse.values())
        #
        # # Now each mother_warehouse[warehouse_id] will have 'final_move' reflecting the required quantity to move
        #
        #
        # for warehouse in mother_warehouse.values():
        #     need_to_move = (warehouse['final_move']* self.product_uom_qty)/ratio_sum
        #     warehouse.update({'need_to_move': round(need_to_move)})
        #
        # # Now, you can calculate total_available_quantity
        # total_available_quantity = sum(warehouse['total'] for warehouse in mother_warehouse.values())
        #
        # # total_available_quantity = sum(quant.quantity - quant.reserved_quantity  for quant in quants)
        # if total_available_quantity <= 0:
        #     self.picking_id.message_post(body="No available quantity in stock for the product.")
        #     return vals_list

        # Demand (product_uom_qty) is the total quantity to move
        move_uom_qty = self.product_uom_qty
        total_qty_moved = 0
        # for i in

        for index, quant in enumerate(quants):
            available_qty = quant.quantity - quant.reserved_quantity
            quant_warehouse_id = quant.lot_id.animal_id.bull_station_id.warehouse_id.id
            # quant_mother_warehouse = mother_warehouse[quant_warehouse_id]

            if available_qty <= 0:
                continue
            # if quant_mother_warehouse['need_to_move'] <=0:
            #     continue
            quant_move = 0
            # if available_qty < quant_mother_warehouse['need_to_move']:
            #     quant_move = available_qty
            #
            # else:
            #     quant_move = quant_mother_warehouse['need_to_move']



            # Create the move line
            vals = {
                'move_id': self.id,
                'product_id': self.product_id.id,
                'location_dest_id': location_dest_id.id,
                'product_uom_id': self.product_uom.id,
                'lot_id': quant.lot_id.id if quant.lot_id else False,
                'company_id': self.company_id.id,
                'location_id': quant.location_id.id,
                'picking_id': self.picking_id.id,
                'quantity': quant_move,  # Set the calculated quantity
            }
            # quant_mother_warehouse['need_to_move'] -= quant_move

            vals_list.append(vals)
            # total_qty_moved += qty_to_move

            # If the total demand is met, stop processing
            # if total_qty_moved >= move_uom_qty:
            #     break

        # # Safety check to ensure the total quantity matches the demand
        # if abs(total_qty_moved - move_uom_qty) > self.product_id.uom_id.rounding:
        #     raise UserError(_("Rounding error: the total moved quantity doesn't match the demand."))

        return vals_list

    def _action_assign(self, force_qty=False):
        """ Assign the lot_id present on the SO line to the stock move lines for rental orders. """
        super()._action_assign(force_qty=force_qty)
        for move in self:
            if move.picking_code != 'outgoing':
                continue
            # if not product.tracking == 'serial':
            #     continue
            # moves = self.filtered(lambda m: m.product_id == move.product_id)
            # sale_lines = moves._get_sale_order_lines()
            move.move_line_ids.unlink()
            move.move_line_ids.create(move._create_move_lines_brac())
            # sale_lines.delivered_lot_ids = [6, 0, []]
            # if not sale_lines.delivered_lot_ids:
                # free_reserved_lots = sale_lines.reserved_lot_ids.filtered(lambda s: s not in moves.move_line_ids.lot_id)
                # to_assign_move_lines = moves.move_line_ids.filtered(
                #     lambda l: l.lot_id not in sale_lines.reserved_lot_ids)
                # for line, lot in zip(to_assign_move_lines, free_reserved_lots):
                #     line.lot_id = lot









