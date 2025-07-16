from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    feed_delivery_id = fields.Many2one('feed.delivery', string='Feed Delivery Ref')
    animal_id = fields.Many2one('animal.profile', string='Animal ID')

    # is_animal_picking = fields.Boolean(string="Is Animal?", default=False, tracking=True,
    #                                    help="Is this picking for animal?")

    def button_validate(self):
        res = super(StockPicking, self).button_validate()
        for picking in self:
            if picking.picking_type_id.code == 'incoming':  # Ensure it's an incoming purchase picking
                for move in picking.move_ids_without_package:  # Loop through the move lines without packages
                    if move.purchase_line_id and move.purchase_line_id.order_id.is_animal_purchase:
                        # Create animal profiles based on the existing lot names
                        for move_line in move.move_line_ids:
                            if move_line.lot_name:  # Ensure that lot_name has been generated
                                purchase_line = move_line.move_id.purchase_line_id
                                warehouse = self.env['stock.warehouse'].sudo().search([('company_id', '=', self.env.company.id), ('lot_stock_id', '=', picking.location_dest_id.id)], limit=1)
                                if not warehouse:
                                    raise ValidationError(
                                        _("No warehouse found for the destination location: %s" % picking.location_dest_id.display_name))
                                bull_station = self.env['bull.station'].sudo().search([('warehouse_id', '=', warehouse.id)], limit=1)
                                if not bull_station:
                                    raise ValidationError(_("No Bull Station found for the destination location: %s" % picking.location_dest_id.display_name))

                                animal_vals = {
                                    'name': move_line.lot_name,  # Use the existing lot_name
                                    'purchase_order_id': purchase_line.order_id.id,
                                    'date_of_birth': purchase_line.date_of_birth,
                                    'type': 'ex_situ',  # Set the type as 'ex_situ'
                                    'breed_id': purchase_line.breed_id.id,
                                    'product_id': purchase_line.product_id.id,
                                    'blood_percentage_id': purchase_line.blood_percentage_id.id,
                                    'animal_type': 'none',
                                    'lot_id': move_line.lot_id.id,
                                    'state': 'quarantine',
                                    'quarantine_start_date': fields.Date.context_today(self),
                                    'bull_station_id': bull_station.id if bull_station else False
                                }
                                animal = self.env['animal.profile'].sudo().create(animal_vals)
                                purchase_line.animal_id = animal.id

                                picking.animal_id = animal.id

        return res
