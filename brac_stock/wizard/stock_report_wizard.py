from odoo import api, fields, models, _
from datetime import datetime, date, timedelta

from odoo.exceptions import UserError


class StockReportWizard(models.TransientModel):
    _name = 'stock.report.wizard'
    _description = 'Stock Report Wizard'

    from_date = fields.Date(string='Date From', required=True)
    to_date = fields.Date(string="To Date", required=True)
    product_ids = fields.Many2many('product.product', string="Products", required=True)
    warehouse_ids = fields.Many2many("stock.warehouse", string="Warehouses", required=True)
    location_type = fields.Selection([('dispatch', 'Dispatch'), ('da', 'DA'), ('damage', 'Damage'), ('final', 'Final')],
                                     string='Location Type', required=True, default='dispatch')

    def get_detailed_report_data(self):
        date_from = datetime.combine(self.from_date, datetime.min.time()) - timedelta(hours=6)
        date_to = datetime.combine(self.to_date, datetime.max.time()) - timedelta(hours=6)
        report_wa_dict = {}
        final_report = {}
        # Loop over warehouses
        for warehouse in self.warehouse_ids:
            lab_location = self.env['stock.location'].search(
                [('warehouse_id', '=', warehouse.id), ('is_lab_location', '=', True)])
            da_location = self.env['stock.location'].search(
                [('warehouse_id', '=', warehouse.id), ('is_da_location', '=', True)])
            dispatch_location = self.env['stock.location'].search(
                [('warehouse_id', '=', warehouse.id), ('is_dispatch_location', '=', True)])
            damage_location = self.env['stock.location'].search(
                [('warehouse_id', '=', warehouse.id), ('is_damage_location', '=', True)])

            if self.location_type == 'dispatch':
                location_id = self.env['stock.location'].search(
                    [('warehouse_id', '=', warehouse.id), ('is_dispatch_location', '=', True)])
            elif self.location_type == 'da':
                location_id = self.env['stock.location'].search(
                    [('warehouse_id', '=', warehouse.id), ('is_da_location', '=', True)])
            elif self.location_type == 'damage':
                location_id = self.env['stock.location'].search(
                    [('warehouse_id', '=', warehouse.id), ('is_damage_location', '=', True)])
            elif self.location_type == 'final':
                location_ids = [lab_location.id, da_location.id, dispatch_location.id, damage_location.id]
            else:
                raise UserError('Please Select Location Type!')

            # Add warehouse to the report dictionary if it doesn't exist
            if warehouse.name not in report_wa_dict:
                report_wa_dict[warehouse.name] = {'warehouse': warehouse.name, 'products': []}

            # Loop over products
            final_report[warehouse.name] = {'warehouse': warehouse.name, 'products': []}
            for product in self.product_ids:
                if self.location_type == 'final':
                    opening_da_stock = product.with_context({"to_date": date_from},
                                                            location=da_location.id).qty_available
                    # opening_lab_stock = product.with_context({"to_date": date_from}, location=lab_location.id).qty_available
                    opening_dispatch_stock = product.with_context({"to_date": date_from},
                                                                  location=dispatch_location.id).qty_available
                    opening_damage_stock = product.with_context({"to_date": date_from},
                                                                location=damage_location.id).qty_available
                    total_stock = opening_da_stock + opening_damage_stock + opening_dispatch_stock
                    from_lab_moves = self.env['stock.move.line'].sudo().search([('product_id', '=', product.id),
                                                                                ('date', '>=', date_from),
                                                                                ('date', '<=', date_to),
                                                                                ('location_dest_id', '=',
                                                                                 dispatch_location.id),
                                                                                ('location_id', '=', lab_location.id),
                                                                                ('state', '=', 'done'),
                                                                                ('picking_type_id.code', '=',
                                                                                 'internal')])
                    from_lab_qty = sum(from_lab_moves.mapped('quantity'))
                    distribution_to_asc_moves = self.env['stock.move.line'].sudo().search(
                        [('product_id', '=', product.id), ('date', '>=', date_from), ('date', '<=', date_to),
                         ('location_id', '=', da_location.id), ('state', '=', 'done'),
                         ('picking_type_id.code', '=', 'internal'),
                         ('picking_id.is_semen_distribution_to_asc', '=', True)])

                    distribution_to_asc_qty = sum(distribution_to_asc_moves.mapped('quantity'))
                    replace_from_asc_moves = self.env['stock.move.line'].sudo().search(
                        [('product_id', '=', product.id), ('date', '>=', date_from), ('date', '<=', date_to),
                         ('move_id.damage_replacement_type', '=', 'replace'), ('location_id', '=', da_location.id),
                         ('state', '=', 'done'),
                         ('picking_type_id.code', '=', 'internal'),
                         ('picking_id.is_semen_distribution_to_asc', '=', True)])

                    replace_from_asc_qty = sum(replace_from_asc_moves.mapped('quantity'))
                    ncp_moves = self.env['stock.move.line'].sudo().search([('product_id', '=', product.id),
                                                                           ('date', '>=', date_from),
                                                                           ('date', '<=', date_to),
                                                                           ('location_id', '=',
                                                                            warehouse.lot_stock_id.id),
                                                                           ('is_ncp_move', '=', True),
                                                                           ('state', '=', 'done'),
                                                                           ('picking_type_id.code', '=',
                                                                            'internal')])
                    ncp_qty = sum(ncp_moves.mapped('quantity'))
                    transfer_to_stock_moves = self.env['stock.move.line'].sudo().search(
                        [('product_id', '=', product.id),
                         ('date', '>=', date_from),
                         ('date', '<=', date_to),
                         ('location_id', '=', warehouse.lot_stock_id.id), ('location_dest_id.usage', '!=',
                                                                           'internal'), ('state', '=', 'done'),
                         ('picking_type_id.code', '=',
                          'internal')])

                    transfer_to_stock_moves_qty = sum(transfer_to_stock_moves.mapped('quantity'))

                    product_dict = {
                        "product_id": product.id,
                        "product_name": product.display_name,
                        "uom_name": product.uom_id.name,
                        "opening_dispatch_stock": opening_dispatch_stock,
                        "opening_da_stock": opening_da_stock,
                        "opening_damage_stock": opening_damage_stock,
                        "total_opening_stock": total_stock,
                        "from_lab": from_lab_qty,
                        "total_semen": total_stock + from_lab_qty,
                        "transfer_to_stock": transfer_to_stock_moves_qty,
                        "total": 0,
                        "distribution_to_asc": distribution_to_asc_qty,
                        "replace_from_asc": replace_from_asc_qty,
                        "ncp": ncp_qty,
                        "closing": distribution_to_asc_qty - replace_from_asc_qty - ncp_qty,
                    }

                    # Append the product data to the corresponding warehouse
                    report_wa_dict[warehouse.name]['products'].append(product_dict)
                else:

                    opening_qty = product.with_context({"to_date": date_from}, location=location_id.id).qty_available

                    from_lab_moves = self.env['stock.move.line'].sudo().search([('product_id', '=', product.id),
                                                                                ('date', '>=', date_from),
                                                                                ('date', '<=', date_to),
                                                                                ('location_dest_id', '=',
                                                                                 location_id.id),
                                                                                ('location_id', '=', lab_location.id),
                                                                                ('state', '=', 'done'),
                                                                                ('picking_type_id.code', '=',
                                                                                 'internal')])
                    from_lab_qty = sum(from_lab_moves.mapped('quantity'))

                    transfer_to_da_moves = self.env['stock.move.line'].sudo().search([('product_id', '=', product.id),
                                                                                      ('date', '>=', date_from),
                                                                                      ('date', '<=', date_to),
                                                                                      ('location_dest_id', '=',
                                                                                       da_location.id),
                                                                                      ('location_id', '=',
                                                                                       location_id.id),
                                                                                      ('state', '=', 'done'),
                                                                                      ('picking_type_id.code', '=',
                                                                                       'internal')])
                    da_qty = sum(transfer_to_da_moves.mapped('quantity'))

                    transfer_to_stock_moves = self.env['stock.move.line'].sudo().search(
                        [('product_id', '=', product.id),
                         ('date', '>=', date_from),
                         ('date', '<=', date_to),
                         ('location_id', '=', location_id
                          .id), ('state', '=', 'done'),
                         ('picking_type_id.code', '=',
                          'internal')])

                    transfer_to_stock_moves_qty = sum(transfer_to_stock_moves.mapped('quantity'))

                    ncp_moves = self.env['stock.move.line'].sudo().search([('product_id', '=', product.id),
                                                                           ('date', '>=', date_from),
                                                                           ('date', '<=', date_to),
                                                                           ('location_id', '=', location_id
                                                                            .id), ('is_ncp_move', '=', True),
                                                                           ('state', '=', 'done'),
                                                                           ('picking_type_id.code', '=',
                                                                            'internal')])
                    ncp_qty = sum(ncp_moves.mapped('quantity'))

                    receive_from_dispatch_moves = self.env['stock.move.line'].sudo().search(
                        [('product_id', '=', product.id), ('date', '>=', date_from), ('date', '<=', date_to),
                         ('location_dest_id', '=', location_id.id), ('location_id', '=', dispatch_location.id),
                         ('state', '=', 'done'), ('picking_type_id.code', '=', 'internal')])

                    receive_from_dispatch_qty = sum(receive_from_dispatch_moves.mapped('quantity'))

                    distribution_to_asc_moves = self.env['stock.move.line'].sudo().search(
                        [('product_id', '=', product.id), ('date', '>=', date_from), ('date', '<=', date_to),
                         ('location_id', '=', location_id.id), ('state', '=', 'done'),
                         ('picking_type_id.code', '=', 'internal'),
                         ('picking_id.is_semen_distribution_to_asc', '=', True)])

                    distribution_to_asc_qty = sum(distribution_to_asc_moves.mapped('quantity'))

                    # Build product data
                    product_dict = {
                        "product_id": product.id,
                        "product_name": product.display_name,
                        "uom_name": product.uom_id.name,
                        "opening_stock": opening_qty,
                        'from_dispatch': receive_from_dispatch_qty,
                        "from_lab": from_lab_qty,
                        "transfer_to_stock": transfer_to_stock_moves_qty,
                        "total": receive_from_dispatch_qty + from_lab_qty - transfer_to_stock_moves_qty,
                        "transfer_to_da": da_qty,
                        "distribution_to_asc": distribution_to_asc_qty,
                        "ncp": ncp_qty,
                        "closing": 0,
                    }

                    # Append the product data to the corresponding warehouse
                    report_wa_dict[warehouse.name]['products'].append(product_dict)

            # Convert dictionary to list of dictionaries for easier handling in the XML template
        response_list = list(report_wa_dict.values())

        return response_list

    def preview_pdf(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_stock.action_brac_stock_report")
        report.sudo().write({"report_type": report_type})

        return report.report_action(self)

    def print_pdf(self):
        report = self.env.ref("brac_stock.action_brac_stock_report")
        report.sudo().write({"report_type": "qweb-pdf"})

        return report.report_action(self)
