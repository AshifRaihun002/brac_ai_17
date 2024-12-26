from odoo import api, fields, models


class StockMove(models.Model):
    _inherit = 'stock.move'

    feed_delivery_id = fields.Many2one('feed.delivery', string="Feed Delivery")
    feed_delivery_line_id = fields.Many2one('feed.delivery.line', string="Feed Delivery Line")
    breeding_line_id = fields.Many2one('breeding.line', string="Breeding Line")
    breeding_id = fields.Many2one('animal.breeding', string="Breeding")
    deworming_id = fields.Many2one('deworming.schedule', string="Deworming")
    vaccination_id = fields.Many2one('vaccination.schedule', string="Vaccination")

    def action_assign_serial(self):
        action = super(StockMove, self).action_assign_serial()
        if self.purchase_line_id and self.purchase_line_id.order_id.is_animal_purchase:
            sequence_number = self.env['ir.sequence'].next_by_code('animal.profile')
            action['context'].update({'default_next_serial_number': sequence_number})
        return action

    def _generate_serial_numbers(self, next_serial, next_serial_count=False, location_id=False):
        res = super(StockMove, self)._generate_serial_numbers(next_serial, next_serial_count, location_id)
        serial_number = int(next_serial)  # Converting the initial serial to an integer
        for move_line in self.move_line_ids:
            purchase_line = move_line.move_id.purchase_line_id
            if purchase_line and purchase_line.order_id.is_animal_purchase:
                if purchase_line.date_of_birth:
                    dob_month = purchase_line.date_of_birth.strftime('%m')
                    dob_year = purchase_line.date_of_birth.strftime('%y')
                else:
                    dob_month = "00"
                    dob_year = "00"

                purchase_year = purchase_line.order_id.date_order.strftime('%y')

                # Generate a unique serial number for each lot
                custom_lot_name = f"{purchase_year}-{serial_number}-{dob_month}-{dob_year}"
                move_line.lot_name = custom_lot_name

                # Increment the serial number for the next move line
                serial_number += 1

        return res

class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    breeding_line_id = fields.Many2one('breeding.line', string="Breeding Line")
    breeding_id = fields.Many2one('animal.breeding', string="Breeding")

