from odoo import api, fields, models


class BullStation(models.Model):
    _name = 'bull.station'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Bull Station'

    name = fields.Char(string='Name', required=True, tracking=True)
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse', tracking=True, store=True, readonly=True)

    @api.model
    def create(self, vals):
        # Create the Bull Station
        bull_station = super(BullStation, self).create(vals)

        lab_location = self.env['stock.location'].sudo().create({
            'name': bull_station.name + ' - Lab',
            'usage': 'internal',
            'is_lab_location': True
        })

        # dispatch_location = self.env['stock.location'].sudo().create({
        #     'name': bull_station.name + ' - Dispatch',
        #     'usage': 'internal',
        #     'is_dispatch_location': True
        # })

        delivery_agent_location = self.env['stock.location'].sudo().create({
            'name': bull_station.name + ' - Distribution Agent',
            'usage': 'internal',
            'is_da_location': True
        })

        damage_location = self.env['stock.location'].sudo().create({
            'name': bull_station.name + ' - Damage Location',
            'usage': 'internal',
            'is_damage_location': True
        })

        # Automatically create a warehouse linked to the Bull Station
        warehouse = self.env['stock.warehouse'].create({
            'name': bull_station.name,
            'code': bull_station.name[:6].upper(),  # Generating a short code for the warehouse
            'company_id': self.env.company.id,
            'bull_station_id': bull_station.id,
            'lab_location_id': lab_location.id,
            # 'wh_disp_loc_id': dispatch_location.id,
            'wh_da_loc_id': delivery_agent_location.id,
            'wh_dmg_loc_id': damage_location.id
        })

        # Update the lab location with the parent location
        lab_location.sudo().write({'location_id': warehouse.view_location_id.id})

        # update the dispatch location with the parent location
        # dispatch_location.sudo().write({'location_id': warehouse.view_location_id.id})

        # update the delivery agent location with the parent location
        delivery_agent_location.sudo().write({'location_id': warehouse.view_location_id.id})

        # update the damage location with the parent location
        damage_location.sudo().write({'location_id': warehouse.view_location_id.id})

        # Update the Bull Station with the new Warehouse
        bull_station.sudo().write({'warehouse_id': warehouse.id})

        return bull_station


class StockWarehouse(models.Model):
    _inherit = 'stock.warehouse'

    bull_station_id = fields.Many2one('bull.station', string='Bull Station', readonly=True)
    lab_location_id = fields.Many2one('stock.location', string='Lab Location', readonly=True)
