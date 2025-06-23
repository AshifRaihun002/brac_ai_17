from odoo import api, models, fields
from datetime import datetime, time


class StrawUseReport(models.Model):
    _name = 'straw.use.report.wizard'
    from_date = fields.Date(string='From Date', required=True, default=fields.Date.today)
    to_date = fields.Date(string='To Date', required=True, default=fields.Date.today)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    def action_fetch_data(self):
        report_data = []
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())

        lab_location = self.bull_station_id.warehouse_id.lab_location_id
        products = self.env['product.product'].sudo().search([('is_straw', '=', True)])

        for product in products:
            move_line = self.env['stock.move.line'].sudo()

            consumption_moves = move_line.search(
                [('product_id', '=', product.id), ('date', '>=', date_from), ('date', '<=', date_to),
                 ('location_id', '=', lab_location.id), ('state', '=', 'done'),
                 ('location_dest_id.usage', '=', 'production')])

            consumption_qty = sum(consumption_moves.mapped('quantity'))

            produced_qty = 0
            bom_lines = self.env['mrp.bom.line'].sudo().search([('product_id', '=', product.id)])
            for bom_line in bom_lines:
                bom = bom_line.bom_id
                final_product = bom.product_id

                produced_moves = move_line.search([
                    ('product_id', '=', final_product.id),
                    ('date', '>=', date_from),
                    ('date', '<=', date_to),
                    ('location_dest_id', '=', lab_location.id),
                    ('state', '=', 'done'),
                    ('location_id.usage', '=', 'production'),
                ])
                produced_qty += sum(produced_moves.mapped('quantity'))

            mos = self.env['mrp.production'].sudo().search([
                ('date_finished', '>=', date_from),
                ('date_finished', '<=', date_to),
                ('bull_station_id', '=', self.bull_station_id.id),
                ('state', '=', 'done')
            ])

            printing_loss = 0.0
            freezing_loss = 0.0
            final_evaluation = 0.0
            other_loss = 0.0

            for mo in mos:
                straw_product_in_mo = None
                for move in mo.move_raw_ids:
                    if move.product_id.id == product.id and move.product_id.is_straw:
                        straw_product_in_mo = move.product_id
                        break

                if not straw_product_in_mo:
                    continue

                checks = mo.check_ids
                printing_loss += sum(checks.mapped('filling_qty')) + sum(checks.mapped('sealing_qty')) + sum(
                    checks.mapped('printing_qty'))
                freezing_loss += sum(checks.mapped('freezing_zone_damage_straw'))
                final_evaluation += sum(checks.mapped('qc_related_straw_loss'))
                other_loss += sum(checks.mapped('other_freezing_straw_loss'))

            loss = consumption_qty - produced_qty
            try:
                loss_percentage = (loss / consumption_qty) * 100
            except ZeroDivisionError:
                loss_percentage = 0

            report_dict = {
                'product_id': product.id,
                'product_name': product.display_name,
                'consumption_qty': consumption_qty,
                'produced_qty': produced_qty,
                'loss': loss,
                'loss_percentage': loss_percentage,
                'printing_loss': printing_loss,
                'freezing_loss': freezing_loss,
                'final_evaluation': final_evaluation,
                'other_loss': other_loss,
            }

            report_data.append(report_dict)

        return {'report_data': report_data}

    def download_excel_action(self):
        report = self.env.ref("brac_production.straw_use_report_xlxs_action")
        data = self.action_fetch_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
