from odoo import models, fields, api, _

from odoo import fields, models, api
from datetime import datetime, timedelta
from odoo.exceptions import ValidationError


class NationalSemenStockReport(models.TransientModel):
    _name = 'national.semen.stock.report.detail.wizard'
    _description = 'National Stock Report Wizard'

    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date', required=True)
    # report_type = fields.Selection(
    #     [('details', 'Details'), ('product_summery', 'Product Summery'), ('roadmap_summery', 'Roadmap Summery')],
    #     string='Report Type', required=True, default='details')
    # bull_station_ids = fields.Many2many('bull.station', required=True)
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
        bull_stations = self.env['bull.station'].search([])
        product_ids = self.product_ids or self.env['product.product'].sudo().search([
            ('is_eligible_jss', '=', True), ('tracking', '=', 'lot')
        ])

        lot_ids = self.env['stock.lot'].search([
            ('product_id', 'in', product_ids.ids),
            ('product_qty', '>', 0)
        ])

        result = {}

        for roadmap in road_maps:
            roadmap_data = {}

            asc_locations = []
            ascs = self.env['misl.area.sales.center'].sudo().search([
                ('roadmap_id', '=', roadmap.id)
            ])
            for asc in ascs:
                if asc.warehouse_id and asc.warehouse_id.lot_stock_id:
                    asc_locations.append(asc.warehouse_id.lot_stock_id.id)

            for product in product_ids:
                product_data = {}

                distribution_qty = self.env['transfer.distribution.line'].sudo().search([
                    ('product_id', '=', product.id),
                    ('roadmap_id', '=', roadmap.id),
                    ('transfer_id.transfer_date', '>=', date_from),
                    ('transfer_id.transfer_date', '<=', date_to),
                    ('transfer_id.state', '=', 'confirm')
                ])
                distribution_qty_sum = sum(distribution_qty.mapped('demand_quantity'))

                requisition_qty = self.env['sales.requisition.line'].sudo().search([
                    ('product_id', '=', product.product_tmpl_id.id),
                    ('requisition_id.roadmap_id', '=', roadmap.id),
                    ('requisition_id.requisition_date', '>=', date_from),
                    ('requisition_id.requisition_date', '<=', date_to),
                    ('requisition_id.state', '=', 'approved')
                ])
                requisition_qty_sum = sum(requisition_qty.mapped('product_qty'))

                sales_in = stock_move_obj.search([
                    ('product_id', '=', product.id),
                    ('location_dest_id', 'in', asc_locations),
                    ('date', '<=', date_to),
                    ('state', '=', 'done'),
                ])
                sales_out = stock_move_obj.search([
                    ('product_id', '=', product.id),
                    ('location_id', 'in', asc_locations),
                    ('date', '<=', date_to),
                    ('state', '=', 'done'),
                ])
                sales_stock_qty = sum(sales_in.mapped('quantity')) - sum(sales_out.mapped('quantity'))

                sale_order_lines = self.env['sale.order.line'].sudo().search([
                    ('product_id', '=', product.id),
                    ('order_id.state', '=', 'sale'),
                    ('order_id.date_order', '>=', date_from),
                    ('order_id.date_order', '<=', date_to),
                    ('order_id.asc_id', 'in', ascs.ids)
                ])
                sale_order_qty = sum(sale_order_lines.mapped('product_uom_qty'))

                total_bull_station_stock = 0.0

                for bull_station in bull_stations:
                    warehouse = self.env['stock.warehouse'].search([
                        ('bull_station_id', '=', bull_station.id)
                    ], limit=1)

                    if not warehouse:
                        continue

                    sc_location = warehouse.lot_stock_id
                    lab_location = warehouse.lab_location_id

                    bs_sc_qty = 0.0
                    bs_lab_qty = 0.0
                    bs_total_qty = 0.0
                    for lot in lot_ids.filtered(
                            lambda l: l.product_id.id == product.id and l.animal_id and l.animal_id.roadmap_id.id == roadmap.id):
                        sc_in = stock_move_obj.search([
                            ('product_id', '=', product.id),
                            ('location_dest_id', '=', sc_location.id),
                            ('lot_id', '=', lot.id),
                            ('date', '<=', date_to),
                            ('state', '=', 'done'),
                        ])
                        sc_out = stock_move_obj.search([
                            ('product_id', '=', product.id),
                            ('location_id', '=', sc_location.id),
                            ('lot_id', '=', lot.id),
                            ('date', '<=', date_to),
                            ('state', '=', 'done'),
                        ])
                        sc_qty = sum(sc_in.mapped('quantity')) - sum(sc_out.mapped('quantity'))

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
                        lab_qty = sum(lab_in.mapped('quantity')) - sum(lab_out.mapped('quantity'))

                        total_qty = sc_qty + lab_qty
                        bs_sc_qty += sc_qty
                        bs_lab_qty += lab_qty
                        bs_total_qty += total_qty

                    station_key = bull_station.name.lower() if bull_station.name else bull_station.name.lower().replace(
                        ' ', '_')
                    product_data[f"{station_key}_sc"] = bs_sc_qty
                    product_data[f"{station_key}_lab"] = bs_lab_qty
                    product_data[f"{station_key}_total"] = bs_total_qty

                product_data.update({
                    'requisition_qty': requisition_qty_sum,
                    'distributed_qty': distribution_qty_sum,
                    'sale_order_qty': sale_order_qty,
                    'sales_stock': sales_stock_qty,
                })

                roadmap_data[product.display_name] = product_data

            if roadmap_data:
                result[roadmap.name] = roadmap_data

        return result

    def download_excel_action(self):
        report = self.env.ref("sales_requisition.national_semen_stock_report_xlxs_action")
        data = self.fetch_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
