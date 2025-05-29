from odoo import fields, models, api
from datetime import datetime, timedelta
from collections import defaultdict
from odoo.exceptions import ValidationError


class NationalStockReport(models.TransientModel):
    _name = 'national.stock.report.wizard'
    _description = 'National Stock Report Wizard'

    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date', required=True)
    report_type = fields.Selection(
        [('details', 'Details'), ('product_summery', 'Product Summery'), ('roadmap_summery', 'Roadmap Summery')],
        string='Report Type', required=True, default='details')
    bull_station_ids = fields.Many2many('bull.station', required=True)
    roadmap_ids = fields.Many2many('misl.roadmap', string='Roadmaps')
    product_ids = fields.Many2many('product.product', domain=[('is_eligible_jss', '=', True)], string='Breeds')

    def fetch_data(self):
        self.ensure_one()
        report_data = defaultdict(
            lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0]))))

        data = {}
        date_from = datetime.combine(self.start_date, datetime.min.time())
        date_to = datetime.combine(self.end_date, datetime.max.time())
        if self.start_date > self.end_date:
            raise ValidationError('The From Date must be earlier than the To Date.')

        stock_move_obj = self.env['stock.move.line']
        road_maps = self.env['misl.roadmap'].search([])
        bull_stations = self.env['bull.station'].search([])
        product_ids = self.env['product.product'].search([('is_eligible_jss', '=', True), ('tracking', '=', 'lot')])
        if self.bull_station_ids:
            bull_stations = self.bull_station_ids
        if self.roadmap_ids:
            road_maps = self.roadmap_ids
        if self.product_ids:
            product_ids = self.product_ids

        lot_ids = self.env['stock.lot'].search([('product_id', 'in', product_ids.ids), ('product_qty', '>', 0)])

        for bull_station in bull_stations:
            bs_data = {}
            if bull_station.name not in data:
                data[bull_station.name] = {}
            for road_map in road_maps:
                rm_sc_sum = 0
                rm_lab_sum = 0
                rm_cls_sum = 0
                if road_map.name not in bs_data:
                    bs_data[road_map.name] = {}
                for product_id in product_ids:
                    p_sc_sum = 0
                    p_lab_sum = 0
                    p_cls_sum = 0
                    if product_id.name not in bs_data[road_map.name]:
                        bs_data[road_map.name][product_id.display_name] = {}
                    for lot in lot_ids:
                        if lot.product_id.id == product_id.id:
                            if not lot.animal_id.id or lot.animal_id.roadmap_id.id != road_map.id:
                                continue
                            if lot.name not in bs_data[road_map.name][
                                product_id.display_name]:
                                bs_data[road_map.name][product_id.display_name][lot.name] = {}


