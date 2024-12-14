from odoo import api, fields, models, _


class StockLot(models.Model):
    _inherit = 'stock.lot'

    roadmap_id = fields.Many2one('misl.roadmap', related='animal_id.roadmap_id', string='Roadmap')
    breed_id = fields.Many2one('animal.breed', related='animal_id.breed_id', string='Breed')


class InheritStockQuant(models.Model):
    _inherit = 'stock.quant'

    roadmap_id = fields.Many2one('misl.roadmap', related='lot_id.roadmap_id', string='Roadmap', store=True)
    breed_id = fields.Many2one('animal.breed', related='lot_id.breed_id', string='Breed', store=True)
    animal_id = fields.Many2one('animal.profile', related='lot_id.animal_id', string='Bull', store=True)
    inventory_quantity_auto_apply = fields.Float(
        'Inventoried Quantity', digits='Product Unit of Measure',
        compute='_compute_inventory_quantity_auto_apply',
        inverse='_set_inventory_quantity', groups='stock.group_stock_user')