from odoo import api, fields, models, _
from datetime import datetime
from collections import defaultdict


class DamageReportWizard(models.TransientModel):
    _name = 'damage.report.wizard'
    _description = 'Damage Report Wizard'

    from_date = fields.Date(string='Date From', required=True)
    to_date = fields.Date(string="To Date", required=True)
    product_ids = fields.Many2many('product.product', string='Products')
    ncp_type = fields.Selection([('asc', 'ASC'), ('lab', 'Lab'), ('supply_chain', 'Supply Chain')],
                     string="Type", tracking=True, default='lab', required=True)

    def _get_detailed_report_data(self):
        report_data = []
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())

        products = self.product_ids or self.env['product.product'].sudo().search([])

        for product in products:
            move_lines = self.env['stock.move.line'].sudo().search([
                ('product_id', '=', product.id),
                ('date', '>=', date_from),
                ('date', '<=', date_to),
                ('state', '=', 'done'),
                ('is_ncp_move', '=', True),
                ('move_id.ncp_id.approval_subtype', '=', self.ncp_type),
            ])

            lot_groups = defaultdict(list)
            for line in move_lines:
                lot_groups[line.lot_id].append(line)

            for lot, lines in lot_groups.items():
                total_qty = sum(l.quantity for l in lines)
                any_date = min(l.date for l in lines)

                report_data.append({
                    'product': product.display_name,
                    'product_id': product.id,
                    'bull_name': lot.animal_id.animal_name,
                    'bull_id': lot.animal_id.name,
                    'breed': lot.animal_id.breed_id.name,
                    'bull_station': lot.animal_id.bull_station_id.name,
                    'date': any_date.date(),
                    'quantity': total_qty,
                })

        return {'report_data': report_data}

    def download_excel_action(self):
        report = self.env.ref("brac_ncp.damage_report_xlxs_action")
        data = self._get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
