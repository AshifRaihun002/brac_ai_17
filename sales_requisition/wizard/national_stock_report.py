from odoo import fields, models, api
from datetime import datetime, timedelta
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
        date_from = datetime.combine(self.start_date, datetime.min.time())
        date_to = datetime.combine(self.end_date, datetime.max.time())

        if self.start_date > self.end_date:
            raise ValidationError('The From Date must be earlier than the To Date.')

        stock_move_obj = self.env['stock.move.line'].sudo()
        road_maps = self.roadmap_ids or self.env['misl.roadmap'].search([])
        bull_stations = self.bull_station_ids or self.env['bull.station'].search([])
        product_ids = self.product_ids or self.env['product.product'].search([
            ('is_eligible_jss', '=', True), ('tracking', '=', 'lot')
        ])

        lot_ids = self.env['stock.lot'].search([
            ('product_id', 'in', product_ids.ids),
            ('product_qty', '>', 0)
        ])

        # Main data dict: bull_station_name -> data
        full_data = {}

        for bull_station in bull_stations:
            bs_data = {}

            warehouse = self.env['stock.warehouse'].search([
                ('bull_station_id', '=', bull_station.id)
            ], limit=1)

            other_bull_station = self.env['bull.station'].sudo().search([('id', '!=', bull_station.id)], limit=1)
            other_bull_warehouse = other_bull_station.warehouse_id
            other_bs_stock = other_bull_warehouse.lot_stock_id

            if not warehouse:
                continue

            supply_chain_location = warehouse.lot_stock_id
            lab_location = warehouse.lab_location_id

            for road_map in road_maps:
                roadmap_data = {}

                for product in product_ids:
                    product_data = {}
                    product_total_sc = 0
                    product_total_lab = 0
                    product_total_other_bs = 0

                    for lot in lot_ids.filtered(
                            lambda l: l.product_id.id == product.id and l.animal_id and l.animal_id.roadmap_id.id == road_map.id):
                        sc_in = stock_move_obj.search([
                            ('product_id', '=', product.id),
                            ('location_dest_id', '=', supply_chain_location.id),
                            ('lot_id', '=', lot.id),
                            ('date', '<=', date_to),
                            ('state', '=', 'done'),
                        ])
                        sc_out = stock_move_obj.search([
                            ('product_id', '=', product.id),
                            ('location_id', '=', supply_chain_location.id),
                            ('lot_id', '=', lot.id),
                            ('date', '<=', date_to),
                            ('state', '=', 'done'),
                        ])

                        other_bs_in = stock_move_obj.search([
                            ('product_id', '=', product.id),
                            ('location_dest_id', '=', other_bs_stock.id),
                            ('lot_id', '=', lot.id),
                            ('date', '<=', date_to),
                            ('state', '=', 'done'),
                        ])

                        other_bs_out = stock_move_obj.search([
                            ('product_id', '=', product.id),
                            ('location_id', '=', other_bs_stock.id),
                            ('lot_id', '=', lot.id),
                            ('date', '<=', date_to),
                            ('state', '=', 'done'),
                        ])

                        lab_in = stock_move_obj.search([
                            ('product_id', '=', product.id),
                            ('location_dest_id', '=', lab_location.id),
                            ('lot_id', '=', lot.id),
                            ('date', '<=', date_to),
                            ('state', '=', 'done'),
                        ])
                        lab_out = stock_move_obj.search([
                            ('product_id', '=', product.id),
                            ('location_id', '=', lab_location.id),
                            ('lot_id', '=', lot.id),
                            ('date', '<=', date_to),
                            ('state', '=', 'done'),
                        ])

                        sc_qty = sum(sc_in.mapped('quantity')) - sum(sc_out.mapped('quantity'))
                        other_bs_total = sum(other_bs_in.mapped('quantity')) - sum(other_bs_out.mapped('quantity'))
                        lab_qty = sum(lab_in.mapped('quantity')) - sum(lab_out.mapped('quantity'))
                        total_sc_qty = sc_qty + other_bs_total
                        total_qty = sc_qty + lab_qty + other_bs_total

                        product_data[lot.name] = {
                            'sc': sc_qty,
                            'other_bs': other_bs_total,
                            'lab': lab_qty,
                            'total_sc': total_sc_qty,
                            'total': total_qty,
                        }

                        product_total_sc += sc_qty
                        product_total_lab += lab_qty
                        product_total_other_bs += other_bs_total

                    if product_data:
                        product_data['__total__'] = {
                            'sc': product_total_sc,
                            'lab': product_total_lab,
                            'total_sc': product_total_sc + product_total_other_bs,
                            'total': product_total_sc + product_total_lab + product_total_other_bs,
                        }
                        roadmap_data[product.display_name] = product_data

                if roadmap_data:
                    bs_data[road_map.name] = roadmap_data

            if bs_data:
                full_data[bull_station.name] = bs_data

        return full_data

    def download_excel_action(self):
        report = self.env.ref("sales_requisition.national_stock_report_xlxs_action")
        data = self.fetch_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action


