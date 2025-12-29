from odoo import models, fields, api, _
from datetime import datetime
from odoo.exceptions import UserError, ValidationError
import logging

_logger = logging.getLogger(__name__)

class StockWarehouse(models.Model):
    _inherit = 'stock.warehouse'

    ln2_distribution_rate = fields.Float(string="Line 2 Distribution Rate", default=0.0)


class CostingSheet(models.Model):
    _name = 'costing.sheet'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Costing Sheet'

    name = fields.Char(string="Name", required=True, help="Name of the Costing Sheet", tracking=True, readonly=True,
                       default=lambda self: _('New'))
    from_date = fields.Date(string="From Date", help="Date of Costing Sheet Start", tracking=True, required=True)
    to_date = fields.Date(string="To Date", help="Date of Costing Sheet End", tracking=True, required=True)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station', tracking=True, required=True)
    total_production = fields.Float(string="Total Production", tracking=True, compute='_compute_total_production')
    costing_line_ids = fields.One2many('costing.sheet.line', 'costing_sheet_id', string="Costing Sheet Line")
    costing_sheet_inventory_line_ids = fields.One2many('costing.sheet.inventory.line', 'costing_sheet_id',
                                                       string="Costing Sheet Inventory Line")
    ln2_quantity = fields.Float(string="Line 2 Quantity", default=0.0)

    def button_select_products(self):
        if not self.bull_station_id:
            raise UserError(_('Please select a Bull Station first!'))

        return {
            'name': _('Costing Product Wizard'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'costing.product.wizard',
            'view_id': self.env.ref('brac_costing.costing_product_wizard_view').id,
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {'default_bull_station_id': self.bull_station_id.id}
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                date = datetime.today().date()
                vals['name'] = self.env['ir.sequence'].next_by_code('costing.type', date) or _('New')
        return super().create(vals_list)

    @api.depends('bull_station_id', 'from_date', 'to_date')
    def _compute_total_production(self):
        for record in self:
            if not record.from_date or not record.to_date:
                record.total_production = 0
                continue

            date_from = datetime.combine(self.from_date, datetime.min.time())
            date_to = datetime.combine(self.to_date, datetime.max.time())

            lab_location = record.bull_station_id.warehouse_id.lab_location_id
            production_location = self.env['stock.location'].sudo().search([('usage', '=', 'production')], limit=1)

            if lab_location and production_location:
                production_moves = self.env['stock.move.line'].sudo().search(
                    [('location_id', '=', production_location.id),
                     ('location_dest_id', '=', lab_location.id),
                     ('state', '=', 'done'),
                     ('date', '>=', date_from),
                     ('date', '<=', date_to)])

                production_qty = sum(production_moves.mapped('quantity')) if production_moves else 0
                record.total_production = production_qty

            else:
                record.total_production = 0

    def action_recompute_costing(self):
        for sheet in self:
            for line in sheet.costing_line_ids:
                line._compute_cost()

            for inv_line in sheet.costing_sheet_inventory_line_ids:
                inv_line._compute_opening_qty()
                inv_line._compute_received_qty()
                inv_line._compute_production_qty()
                inv_line._compute_production_rate()
                inv_line._compute_production_total()
                inv_line._compute_sales_qty()
                inv_line._compute_transfer_qty()
                inv_line._compute_closing_qty()

            sheet._compute_total_production()
            sheet.message_post(body=_(f"Costing and inventory lines recomputed by {self.env.user.name}"))

    # def button_print_cost_sheet(self):
    #     report_data = []
    #
    #     for line in self.costing_line_ids:
    #         product = line.product_id
    #         cost_type_line = self.env['cost.type.line'].sudo().search([
    #             ('product_id', '=', product.id),
    #         ], limit=1)
    #
    #         if cost_type_line and cost_type_line.cost_product_id:
    #             cost_product_id = cost_type_line.cost_product_id.id
    #             cost_type_id = cost_type_line.cost_type_id.id
    #             date_from = self.from_date
    #             date_to = self.to_date
    #
    #             move_lines = self.env['account.move.line'].sudo().search([
    #                 ('account_id.cost_type_id', '=', cost_type_id),
    #                 ('product_id', '=', cost_product_id),
    #                 ('date', '>=', date_from),
    #                 ('date', '<=', date_to),
    #             ])
    #
    #             grouped_costs = {}
    #             for move_line in move_lines:
    #                 account_id = move_line.account_id.id
    #                 debit = move_line.debit
    #                 credit = move_line.credit
    #                 if account_id not in grouped_costs:
    #                     grouped_costs[account_id] = {'debit': 0, 'credit': 0}
    #                 grouped_costs[account_id]['debit'] += debit
    #                 grouped_costs[account_id]['credit'] += credit
    #
    #             account_costs = {}
    #             for account_id, values in grouped_costs.items():
    #                 total_debit = values['debit']
    #                 total_credit = values['credit']
    #                 cost = abs(total_debit - total_credit)
    #                 try:
    #                     actual_cost = cost / self.total_production
    #                 except ZeroDivisionError:
    #                     actual_cost = 0
    #
    #                 account_costs[account_id] = {
    #                     'name': self.env['account.account'].sudo().browse(account_id).name,
    #                     'cost': actual_cost,
    #                 }
    #
    #             report_data.append({
    #                 'product': product.name,
    #                 'account_costs': account_costs,
    #             })
    #
    #     if report_data:
    #         return self.env.ref('brac_costing.action_costing_sheet_report').report_action(self, data={
    #             'report_data': report_data})
    #     else:
    #         raise UserError(_("No data found for the report."))

    # def button_print_cost_sheet(self):
    #     report_data = []
    #
    #     products = self.costing_line_ids.mapped('product_id')
    #     cost_types = self.env['cost.type'].sudo().search([])
    #     analytic_account_id = self.bull_station_id.analytic_account_id.id if self.bull_station_id else None
    #
    #     grand_totals = {}
    #     grand_total_depreciation = 0
    #
    #     for product in products:
    #         cost_type_costs = {}
    #         product_total = 0
    #
    #         for cost_type in cost_types:
    #             date_from = self.from_date
    #             date_to = self.to_date
    #
    #             if cost_type.code == 'BULL_FEED':
    #                 feed_lines = self.env['feed.delivery.line'].sudo().search([
    #                     ('feed_delivery_id.from_date', '>=', date_from),
    #                     ('feed_delivery_id.to_date', '<=', date_to),
    #                     ('feed_delivery_id.bull_station_id', '=', self.bull_station_id.id),
    #                     ('animal_id.straw_product_id', '=', product.id)
    #                 ])
    #
    #                 total_feed_cost = sum(feed_lines.mapped('feed_cost'))
    #
    #                 try:
    #                     actual_cost = total_feed_cost / self.total_production
    #                 except ZeroDivisionError:
    #                     actual_cost = 0
    #
    #                 cost_type_costs[cost_type.name] = actual_cost
    #                 product_total += actual_cost
    #                 grand_totals[cost_type.name] = grand_totals.get(cost_type.name, 0) + actual_cost
    #                 continue
    #
    #             cost_type_lines = cost_type.cost_type_line_ids.filtered(lambda l: l.product_id.id == product.id)
    #             has_cost_product = any(line.cost_product_id for line in cost_type_lines)
    #
    #             domain = [
    #                 ('account_id.cost_type_id', '=', cost_type.id),
    #                 ('date', '>=', date_from),
    #                 ('date', '<=', date_to),
    #                 ('parent_state', '=', 'posted')
    #             ]
    #
    #             if analytic_account_id:
    #                 domain.append(("analytic_distribution", "ilike", f"{self.bull_station_id.analytic_account_id.name}") )
    #
    #             if has_cost_product:
    #                 cost_product_ids = cost_type_lines.mapped('cost_product_id').ids
    #                 domain.append(('product_id', 'in', cost_product_ids))
    #
    #             move_lines = self.env['account.move.line'].sudo().search(domain)
    #             total_debit = sum(move_lines.mapped('debit'))
    #             total_credit = sum(move_lines.mapped('credit'))
    #             cost = abs(total_debit - total_credit)
    #
    #             try:
    #                 actual_cost = cost / self.total_production
    #             except ZeroDivisionError:
    #                 actual_cost = 0
    #
    #             cost_type_costs[cost_type.name] = actual_cost
    #             product_total += actual_cost
    #             grand_totals[cost_type.name] = grand_totals.get(cost_type.name, 0) + actual_cost
    #
    #         depreciation = self.costing_line_ids.filtered(lambda l: l.product_id == product).depreciation_on_bull
    #         cost_type_costs['Depreciation on Bull'] = depreciation
    #         product_total += depreciation
    #         grand_total_depreciation += depreciation
    #
    #         cost_type_costs['Total'] = product_total
    #
    #         report_data.append({
    #             'product': product.display_name,
    #             'costs': cost_type_costs,
    #         })
    #
    #     if report_data:
    #         grand_total_row = {
    #             'product': 'Grand Total',
    #             'costs': {}
    #         }
    #
    #         for cost_type in cost_types:
    #             grand_total_row['costs'][cost_type.name] = grand_totals.get(cost_type.name, 0)
    #
    #         grand_total_row['costs']['Depreciation on Bull'] = grand_total_depreciation
    #         grand_total_row['costs']['Total'] = sum(grand_totals.values()) + grand_total_depreciation
    #
    #         report_data.append(grand_total_row)
    #
    #         return self.env.ref('brac_costing.action_costing_sheet_report').report_action(self, data={
    #             'report_data': report_data
    #         })
    #     else:
    #         raise UserError(_("No data found for the report."))

    # def button_print_cost_sheet(self):
    #     report_data = []
    #
    #     products = self.costing_line_ids.mapped('product_id')
    #     cost_types = self.env['cost.type'].sudo().search([])
    #     analytic_account_id = self.bull_station_id.analytic_account_id.id if self.bull_station_id else None
    #     production_location = self.env['stock.location'].sudo().search([('usage', '=', 'production')], limit=1)
    #
    #     grand_totals = {}
    #     grand_total_depreciation = 0
    #     grand_total_oh = 0
    #
    #     buck_product = self.env['product.product'].sudo().search([('is_buck_semen', '=', True)], limit=1)
    #     jamunapari_product = self.env['product.product'].sudo().search([('is_jamunapari_semen', '=', True)], limit=1)
    #
    #     date_from = self.from_date
    #     date_to = self.to_date
    #
    #     buck_feed_lines = self.env['feed.delivery.line'].sudo().search([
    #         ('feed_delivery_id.from_date', '>=', date_from),
    #         ('feed_delivery_id.to_date', '<=', date_to),
    #         ('feed_delivery_id.bull_station_id', '=', self.bull_station_id.id),
    #         ('animal_id.straw_product_id', '=', buck_product.id)
    #     ]) if buck_product else self.env['feed.delivery.line']
    #     buck_feed_cost = sum(buck_feed_lines.mapped('feed_cost'))
    #
    #     buck_production_qty = 0
    #     if buck_product:
    #         buck_move_lines = self.env['stock.move.line'].sudo().search([
    #             ('product_id', '=', buck_product.id),
    #             ('location_id', '=', production_location.id),
    #             ('location_dest_id', '=', self.bull_station_id.warehouse_id.lab_location_id.id),
    #             ('state', '=', 'done'),
    #             ('date', '>=', date_from),
    #             ('date', '<=', date_to),
    #         ])
    #         buck_production_qty = sum(buck_move_lines.mapped('quantity')) if buck_move_lines else 0
    #
    #     jamunapari_feed_lines = self.env['feed.delivery.line'].sudo().search([
    #         ('feed_delivery_id.from_date', '>=', date_from),
    #         ('feed_delivery_id.to_date', '<=', date_to),
    #         ('feed_delivery_id.bull_station_id', '=', self.bull_station_id.id),
    #         ('animal_id.straw_product_id', '=', jamunapari_product.id)
    #     ]) if jamunapari_product else self.env['feed.delivery.line']
    #     jamunapari_feed_cost = sum(jamunapari_feed_lines.mapped('feed_cost'))
    #
    #     jamunapari_production_qty = 0
    #     if jamunapari_product:
    #         jamunapari_move_lines = self.env['stock.move.line'].sudo().search([
    #             ('product_id', '=', jamunapari_product.id),
    #             ('location_id', '=', production_location.id),
    #             ('location_dest_id', '=', self.bull_station_id.warehouse_id.lab_location_id.id),
    #             ('state', '=', 'done'),
    #             ('date', '>=', date_from),
    #             ('date', '<=', date_to),
    #         ])
    #         jamunapari_production_qty = sum(jamunapari_move_lines.mapped('quantity')) if jamunapari_move_lines else 0
    #
    #     for product in products:
    #         cost_type_costs = {}
    #         product_total = 0
    #         product_oh = 0
    #
    #         for cost_type in cost_types:
    #             if cost_type.code == 'BULL_FEED':
    #                 if product == buck_product:
    #                     try:
    #                         actual_cost = buck_feed_cost / buck_production_qty
    #                     except ZeroDivisionError:
    #                         actual_cost = 0
    #                 elif product == jamunapari_product:
    #                     try:
    #                         actual_cost = jamunapari_feed_cost / jamunapari_production_qty
    #                     except ZeroDivisionError:
    #                         actual_cost = 0
    #                 else:
    #                     cost_type_lines = cost_type.cost_type_line_ids.filtered(lambda l: l.product_id.id == product.id)
    #                     has_cost_product = any(line.cost_product_id for line in cost_type_lines)
    #
    #                     domain = [
    #                         ('account_id.cost_type_id', '=', cost_type.id),
    #                         ('date', '>=', date_from),
    #                         ('date', '<=', date_to),
    #                         ('parent_state', '=', 'posted')
    #                     ]
    #
    #                     if analytic_account_id:
    #                         domain.append(
    #                             ("analytic_distribution", "ilike", f"{self.bull_station_id.analytic_account_id.name}"))
    #
    #                     if has_cost_product:
    #                         cost_product_ids = cost_type_lines.mapped('cost_product_id').ids
    #                         domain.append(('product_id', 'in', cost_product_ids))
    #
    #                     move_lines = self.env['account.move.line'].sudo().search(domain)
    #                     total_debit = sum(move_lines.mapped('debit'))
    #                     total_credit = sum(move_lines.mapped('credit'))
    #                     cost = abs(total_debit - total_credit)
    #
    #                     adjusted_production = self.total_production - buck_production_qty - jamunapari_production_qty
    #                     cost_to_be_allocated = cost - buck_feed_cost - jamunapari_feed_cost
    #                     try:
    #                         actual_cost = cost_to_be_allocated / adjusted_production
    #                     except ZeroDivisionError:
    #                         actual_cost = 0
    #
    #                 cost_type_costs[cost_type.name] = actual_cost
    #                 product_total += actual_cost
    #                 grand_totals[cost_type.name] = grand_totals.get(cost_type.name, 0) + actual_cost
    #
    #                 if cost_type.code != 'WAGE':
    #                     product_oh += actual_cost
    #                 continue
    #
    #             cost_type_lines = cost_type.cost_type_line_ids.filtered(lambda l: l.product_id.id == product.id)
    #             has_cost_product = any(line.cost_product_id for line in cost_type_lines)
    #
    #             domain = [
    #                 ('account_id.cost_type_id', '=', cost_type.id),
    #                 ('date', '>=', date_from),
    #                 ('date', '<=', date_to),
    #                 ('parent_state', '=', 'posted')
    #             ]
    #
    #             if analytic_account_id:
    #                 domain.append(
    #                     ("analytic_distribution", "ilike", f"{self.bull_station_id.analytic_account_id.name}"))
    #
    #             if has_cost_product:
    #                 cost_product_ids = cost_type_lines.mapped('cost_product_id').ids
    #                 domain.append(('product_id', 'in', cost_product_ids))
    #
    #             move_lines = self.env['account.move.line'].sudo().search(domain)
    #             total_debit = sum(move_lines.mapped('debit'))
    #             total_credit = sum(move_lines.mapped('credit'))
    #             cost = abs(total_debit - total_credit)
    #
    #             try:
    #                 actual_cost = cost / self.total_production
    #             except ZeroDivisionError:
    #                 actual_cost = 0
    #
    #             cost_type_costs[cost_type.name] = actual_cost
    #             product_total += actual_cost
    #             grand_totals[cost_type.name] = grand_totals.get(cost_type.name, 0) + actual_cost
    #
    #             if cost_type.code != 'WAGE':
    #                 product_oh += actual_cost
    #
    #         depreciation = self.costing_line_ids.filtered(lambda l: l.product_id == product).depreciation_on_bull
    #         cost_type_costs['Depreciation on Bull'] = depreciation
    #         product_total += depreciation
    #         product_oh += depreciation
    #         grand_total_depreciation += depreciation
    #
    #         cost_type_costs['OH'] = product_oh
    #         product_total += product_oh
    #         grand_total_oh += product_oh
    #
    #         cost_type_costs['Total'] = product_total
    #
    #         report_data.append({
    #             'product': product.display_name,
    #             'costs': cost_type_costs,
    #         })
    #
    #     if report_data:
    #         grand_total_row = {
    #             'product': 'Grand Total',
    #             'costs': {}
    #         }
    #
    #         for cost_type in cost_types:
    #             grand_total_row['costs'][cost_type.name] = grand_totals.get(cost_type.name, 0)
    #
    #         grand_total_row['costs']['Depreciation on Bull'] = grand_total_depreciation
    #         grand_total_row['costs']['OH'] = grand_total_oh
    #         grand_total_row['costs']['Total'] = sum(grand_totals.values()) + grand_total_depreciation + grand_total_oh
    #
    #         report_data.append(grand_total_row)
    #
    #         return self.env.ref('brac_costing.action_costing_sheet_report').report_action(self, data={
    #             'report_data': report_data
    #         })
    #     else:
    #         raise UserError("No data found for the report.")
    #

    def button_print_cost_sheet(self):
        report_data = []

        products = self.costing_line_ids.mapped('product_id')
        cost_types = self.env['cost.type'].sudo().search([])
        analytic_account_id = self.bull_station_id.analytic_account_id.id if self.bull_station_id else None
        production_location = self.env['stock.location'].sudo().search([('usage', '=', 'production')], limit=1)

        grand_totals = {}
        grand_total_depreciation = 0

        buck_product = self.env['product.product'].sudo().search([('is_buck_semen', '=', True)], limit=1)
        jamunapari_product = self.env['product.product'].sudo().search([('is_jamunapari_semen', '=', True)],
                                                                       limit=1)

        date_from = self.from_date
        date_to = self.to_date

        buck_feed_cost = self.get_feed_cost(buck_product)
        jamunapari_feed_cost = self.get_feed_cost(jamunapari_product)
        other_feed_cost = self.get_other_feed_cost(buck_product, jamunapari_product)

        buck_production_qty = self.get_production_qty(buck_product, production_location)
        _logger.info("Buck production qty: %s", buck_production_qty)
        jamunapari_production_qty = self.get_production_qty(jamunapari_product, production_location)
        _logger.info("Jamunapari production qty: %s", jamunapari_production_qty)

        for product in products:
            cost_type_costs = {}
            product_total = 0

            for cost_type in cost_types:
                if cost_type.code == 'BULL_FEED':
                    if product == buck_product:
                        _logger.info("buck_feed_cost: %s", buck_feed_cost)
                        actual_cost = buck_feed_cost / buck_production_qty if buck_production_qty else 0
                    elif product == jamunapari_product:
                        _logger.info("jamunapari_feed_cost: %s", jamunapari_feed_cost)
                        actual_cost = jamunapari_feed_cost / jamunapari_production_qty if jamunapari_production_qty else 0
                    else:
                        cost_type_lines = self.get_cost_type_lines(cost_type, product)
                        move_lines = self.compute_move_line_cost(cost_type, cost_type_lines, analytic_account_id)

                        cost = abs(sum(move_lines.mapped('debit')) - sum(move_lines.mapped('credit')))
                        _logger.info("Cost: %s", cost)
                        adjusted_production = self.total_production - buck_production_qty - jamunapari_production_qty
                        cost_to_be_allocated = cost - buck_feed_cost - jamunapari_feed_cost
                        _logger.info("Bull Production: %s", adjusted_production)
                        _logger.info("Bull Feed Cost: %s", cost_to_be_allocated)

                        actual_cost = cost_to_be_allocated / adjusted_production if adjusted_production else 0

                    cost_type_costs[cost_type.name] = actual_cost
                    product_total += actual_cost
                    grand_totals[cost_type.name] = grand_totals.get(cost_type.name, 0) + actual_cost
                    continue

                if cost_type.code == 'LAB_MAT':
                    products = self.env['product.template'].sudo().search([('cost_type_id', '=', cost_type.id)])
                    move_lines = self.env['account.move.line'].sudo().search([
                        ('account_id.cost_type_id', '=', cost_type.id),
                        ('date', '>=', date_from),
                        ('date', '<=', date_to),
                        ('parent_state', '=', 'posted'),
                        ('product_id.product_tmpl_id', 'in', products.ids),
                        ('analytic_distribution', 'ilike', f"{self.bull_station_id.analytic_account_id.name}")
                    ])

                    cost = abs(sum(move_lines.mapped('debit')) - sum(move_lines.mapped('credit')))
                    actual_cost = cost / self.total_production if self.total_production else 0

                    cost_type_costs[cost_type.name] = actual_cost
                    product_total += actual_cost
                    grand_totals[cost_type.name] = grand_totals.get(cost_type.name, 0) + actual_cost
                    continue

                if cost_type.code == 'LN2_SHEATH':
                    templates = self.env['product.template'].sudo().search([('cost_type_id', '=', cost_type.id)])
                    product_variants = templates.mapped('product_variant_ids')

                    ln2_cost = 0.0
                    total_cost = 0.0

                    for prod in product_variants:
                        if prod.is_ln2_product:
                            if self.total_production:
                                ln2_cost = (prod.standard_price * self.ln2_quantity) / self.total_production
                        else:
                            total_cost += prod.standard_price

                    actual_cost = total_cost + ln2_cost

                    cost_type_costs[cost_type.name] = actual_cost
                    product_total += actual_cost
                    grand_totals[cost_type.name] = grand_totals.get(cost_type.name, 0.0) + actual_cost
                    continue

                # if cost_type.code == 'LN2_SHEATH':
                #     templates = self.env['product.template'].sudo().search([('cost_type_id', '=', cost_type.id)])
                #     product_variants = templates.mapped('product_variant_ids')
                #
                #     cost_type_lines = self.env['cost.type.line'].sudo().search([
                #         ('cost_type_id', '=', cost_type.id),
                #         ('cost_product_ids', 'in', product_variants.ids)
                #     ])
                #
                #     product_ids = cost_type_lines.mapped('cost_product_ids').ids
                #     account_ids = cost_type_lines.mapped('account_ids').ids
                #
                #     domain = [
                #         ('date', '>=', date_from),
                #         ('date', '<=', date_to),
                #         ('parent_state', '=', 'posted')
                #     ]
                #
                #     if product_ids:
                #         domain.append(('product_id', 'in', product_ids))
                #     if account_ids:
                #         domain.append(('account_id', 'in', account_ids))
                #     if analytic_account_id:
                #         domain.append(
                #             ('analytic_distribution', 'ilike', f"{self.bull_station_id.analytic_account_id.name}"))
                #
                #     move_lines = self.env['account.move.line'].sudo().search(domain)
                #
                #     total_actual_cost = 0.0
                #     for prod in self.env['product.product'].browse(product_ids):
                #         product_lines = move_lines.filtered(lambda l: l.product_id == prod)
                #         product_cost = abs(sum(product_lines.mapped('debit')) - sum(product_lines.mapped('credit')))
                #         product_qty = abs(sum(product_lines.mapped('quantity')))
                #         if product_qty > 0:
                #             actual_cost = product_cost / product_qty
                #             _logger.info("Product name and cost: %s, %s", prod.name, actual_cost)
                #             total_actual_cost += actual_cost
                #
                #     cost_type_costs[cost_type.name] = total_actual_cost
                #     product_total += total_actual_cost
                #     grand_totals[cost_type.name] = grand_totals.get(cost_type.name, 0) + total_actual_cost
                #     continue

                if cost_type.code == 'STRAW':
                    cost_type_lines = self.get_cost_type_lines(cost_type, product)

                    product_ids = cost_type_lines.mapped('cost_product_ids').ids
                    account_ids = cost_type_lines.mapped('account_ids').ids

                    domain = [
                        ('date', '>=', date_from),
                        ('date', '<=', date_to),
                        ('parent_state', '=', 'posted')
                    ]

                    if product_ids:
                        domain.append(('product_id', 'in', product_ids))
                    if account_ids:
                        domain.append(('account_id', 'in', account_ids))

                    move_lines = self.env['account.move.line'].sudo().search(domain)

                    cost = abs(sum(move_lines.mapped('debit')) - sum(move_lines.mapped('credit')))
                    total_qty = abs(sum(move_lines.mapped('quantity')))
                    actual_cost = cost / total_qty if total_qty > 0 else 0

                    cost_type_costs[cost_type.name] = actual_cost
                    product_total += actual_cost
                    grand_totals[cost_type.name] = grand_totals.get(cost_type.name, 0) + actual_cost
                    continue

                cost_type_lines = self.get_cost_type_lines(cost_type, product)
                move_lines = self.compute_move_line_cost(cost_type, cost_type_lines, analytic_account_id)

                cost = abs(sum(move_lines.mapped('debit')) - sum(move_lines.mapped('credit')))
                actual_cost = cost / self.total_production if self.total_production else 0

                cost_type_costs[cost_type.name] = actual_cost
                product_total += actual_cost
                grand_totals[cost_type.name] = grand_totals.get(cost_type.name, 0) + actual_cost

            depreciation = self.costing_line_ids.filtered(lambda l: l.product_id == product).depreciation_on_bull
            cost_type_costs['Depreciation on Bull'] = depreciation
            product_total += depreciation
            grand_total_depreciation += depreciation

            overhead_cost = sum(val for key, val in cost_type_costs.items()
                                if key not in ['Depreciation on Bull', 'Total'] and
                                not self.env['cost.type'].sudo().search(
                                    [('name', '=', key), ('code', '=', 'WAGE')]))
            overhead_cost += depreciation
            cost_type_costs['OH'] = overhead_cost

            cost_type_costs['Total'] = product_total

            report_data.append({
                'product': product.display_name,
                'costs': cost_type_costs,
            })

        if report_data:
            grand_total_row = {
                'product': 'Grand Total',
                'costs': {}
            }

            for cost_type in cost_types:
                if cost_type.code != 'WAGE':
                    grand_total_row['costs'][cost_type.name] = grand_totals.get(cost_type.name, 0)

            grand_total_row['costs']['Depreciation on Bull'] = grand_total_depreciation
            grand_total_row['costs']['OH'] = sum(v for k, v in grand_totals.items()
                                                 if self.env['cost.type'].sudo().search(
                [('name', '=', k), ('code', '!=', 'WAGE')])) + grand_total_depreciation
            grand_total_row['costs']['Total'] = sum(grand_totals.values()) + grand_total_depreciation

            report_data.append(grand_total_row)

            return self.env.ref('brac_costing.action_costing_sheet_report').report_action(self, data={
                'report_data': report_data
            })
        else:
            raise UserError("No data found for the report.")


    def get_production_qty(self, product, production_location):
        if not product:
            return 0
        move_lines = self.env['stock.move.line'].sudo().search([
            ('product_id', '=', product.id),
            ('location_id', '=', production_location.id),
            ('location_dest_id', '=', self.bull_station_id.warehouse_id.lab_location_id.id),
            ('state', '=', 'done'),
            ('date', '>=', self.from_date),
            ('date', '<=', self.to_date),
        ])
        return sum(move_lines.mapped('quantity'))

    def get_feed_cost(self, product):
        if not product:
            return 0
        feed_lines = self.env['feed.delivery.line'].sudo().search([
            ('feed_delivery_id.from_date', '>=', self.from_date),
            ('feed_delivery_id.to_date', '<=', self.to_date),
            ('feed_delivery_id.bull_station_id', '=', self.bull_station_id.id),
            ('feed_delivery_id.state', '=', 'delivered'),
            ('animal_id.straw_product_id', '=', product.id)
        ])
        return sum(feed_lines.mapped('feed_cost'))

    def get_other_feed_cost(self, buck_product, jamunapari_product):
        if not buck_product or not jamunapari_product:
            return 0
        feed_lines = self.env['feed.delivery.line'].sudo().search([
            ('feed_delivery_id.from_date', '>=', self.from_date),
            ('feed_delivery_id.to_date', '<=', self.to_date),
            ('feed_delivery_id.bull_station_id', '=', self.bull_station_id.id),
            ('feed_delivery_id.state', '=', 'delivered'),
            ('animal_id.straw_product_id', '!=', buck_product.id),
            ('animal_id.straw_product_id', '!=', jamunapari_product.id)
        ])
        return sum(feed_lines.mapped('feed_cost'))


    def compute_move_line_cost(self, cost_type, cost_type_lines, analytic_account_id):
        domain = [
            ('date', '>=', self.from_date),
            ('date', '<=', self.to_date),
            ('parent_state', '=', 'posted'),
            ('account_id.cost_type_id', '=', cost_type.id),
        ]

        if analytic_account_id:
            domain.append(("analytic_distribution", "ilike", f"{self.bull_station_id.analytic_account_id.name}"))

        if cost_type_lines:
            cost_product_ids = []
            for line in cost_type_lines:
                cost_product_ids += line.cost_product_ids.ids
            if cost_product_ids:
                domain.append(('product_id', 'in', cost_product_ids))

        return self.env['account.move.line'].sudo().search(domain)

    def get_cost_type_lines(self, cost_type, product):
        return cost_type.cost_type_line_ids.filtered(lambda l: l.product_id == product)


class CostingSheetLine(models.Model):
    _name = 'costing.sheet.line'
    _description = 'Costing Sheet Line'

    costing_sheet_id = fields.Many2one('costing.sheet', string='Costing Sheet')
    # cost_type_id = fields.Many2one('cost.type', string='Cost Type')
    product_id = fields.Many2one('product.product', string='Product')
    depreciation_on_bull = fields.Float(string='Depreciation on Bull')
    cost = fields.Float(string='Cost')

    # @api.depends('product_id', 'costing_sheet_id.from_date', 'costing_sheet_id.to_date',
    #              'costing_sheet_id.bull_station_id')
    def _compute_cost(self):
        for line in self:
            product = line.product_id
            sheet = line.costing_sheet_id

            if not product or not sheet or not sheet.from_date or not sheet.to_date:
                line.cost = 0
                continue

            cost_types = self.env['cost.type'].sudo().search([])
            production_location = self.env['stock.location'].sudo().search([('usage', '=', 'production')], limit=1)
            analytic_account_id = sheet.bull_station_id.analytic_account_id.id if sheet.bull_station_id else None

            date_from = sheet.from_date
            date_to = sheet.to_date

            buck_product = self.env['product.product'].sudo().search([('is_buck_semen', '=', True)], limit=1)
            jamunapari_product = self.env['product.product'].sudo().search([('is_jamunapari_semen', '=', True)],
                                                                           limit=1)

            buck_feed_cost = sheet.get_feed_cost(buck_product)
            jamunapari_feed_cost = sheet.get_feed_cost(jamunapari_product)

            buck_production_qty = sheet.get_production_qty(buck_product, production_location)
            jamunapari_production_qty = sheet.get_production_qty(jamunapari_product, production_location)

            product_total = 0

            for cost_type in cost_types:
                if cost_type.code == 'BULL_FEED':
                    if product == buck_product:
                        actual_cost = buck_feed_cost / buck_production_qty if buck_production_qty else 0
                    elif product == jamunapari_product:
                        actual_cost = jamunapari_feed_cost / jamunapari_production_qty if jamunapari_production_qty else 0
                    else:
                        cost_type_lines = sheet.get_cost_type_lines(cost_type, product)
                        move_lines = sheet.compute_move_line_cost(cost_type, cost_type_lines, analytic_account_id)

                        cost = abs(sum(move_lines.mapped('debit')) - sum(move_lines.mapped('credit')))
                        adjusted_production = sheet.total_production - buck_production_qty - jamunapari_production_qty
                        cost_to_be_allocated = cost - buck_feed_cost - jamunapari_feed_cost

                        actual_cost = cost_to_be_allocated / adjusted_production if adjusted_production else 0

                    product_total += actual_cost
                    continue

                if cost_type.code == 'LAB_MAT':
                    tmpl_ids = self.env['product.template'].sudo().search([('cost_type_id', '=', cost_type.id)]).ids
                    move_lines = self.env['account.move.line'].sudo().search([
                        ('account_id.cost_type_id', '=', cost_type.id),
                        ('date', '>=', date_from),
                        ('date', '<=', date_to),
                        ('parent_state', '=', 'posted'),
                        ('product_id.product_tmpl_id', 'in', tmpl_ids),
                        ('analytic_distribution', 'ilike', f"{sheet.bull_station_id.analytic_account_id.name}")
                    ])
                    cost = abs(sum(move_lines.mapped('debit')) - sum(move_lines.mapped('credit')))
                    actual_cost = cost / sheet.total_production if sheet.total_production else 0

                    product_total += actual_cost
                    continue

                if cost_type.code == 'LN2_SHEATH':
                    products = self.env['product.template'].sudo().search([('cost_type_id', '=', cost_type.id)])
                    move_lines = self.env['account.move.line'].sudo().search([
                        ('account_id.cost_type_id', '=', cost_type.id),
                        ('date', '>=', date_from),
                        ('date', '<=', date_to),
                        ('parent_state', '=', 'posted'),
                        ('product_id.product_tmpl_id', 'in', products.ids),
                        ('analytic_distribution', 'ilike', f"{sheet.bull_station_id.analytic_account_id.name}")
                    ])

                    total_actual_cost = 0.0

                    for prod in move_lines.mapped('product_id'):
                        product_lines = move_lines.filtered(lambda l: l.product_id == prod)
                        product_cost = abs(sum(product_lines.mapped('debit')) - sum(product_lines.mapped('credit')))
                        product_qty = abs(sum(product_lines.mapped('quantity')))
                        if product_qty > 0:
                            actual_cost = product_cost / product_qty
                            total_actual_cost += actual_cost

                    product_total += total_actual_cost
                    continue

                if cost_type.code == 'STRAW':
                    cost_type_lines = sheet.get_cost_type_lines(cost_type, product)

                    product_ids = cost_type_lines.mapped('cost_product_ids').ids
                    account_ids = cost_type_lines.mapped('account_ids').ids

                    domain = [
                        ('date', '>=', date_from),
                        ('date', '<=', date_to),
                        ('parent_state', '=', 'posted')
                    ]

                    if product_ids:
                        domain.append(('product_id', 'in', product_ids))
                    if account_ids:
                        domain.append(('account_id', 'in', account_ids))

                    move_lines = self.env['account.move.line'].sudo().search(domain)

                    cost = abs(sum(move_lines.mapped('debit')) - sum(move_lines.mapped('credit')))
                    total_qty = abs(sum(move_lines.mapped('quantity')))
                    actual_cost = cost / total_qty if total_qty else 0

                    product_total += actual_cost
                    continue

                cost_type_lines = sheet.get_cost_type_lines(cost_type, product)
                move_lines = sheet.compute_move_line_cost(cost_type, cost_type_lines, analytic_account_id)

                cost = abs(sum(move_lines.mapped('debit')) - sum(move_lines.mapped('credit')))
                actual_cost = cost / sheet.total_production if sheet.total_production else 0

                product_total += actual_cost

            # Finally, add Depreciation
            product_total += line.depreciation_on_bull

            # Save
            line.cost = product_total

class CostingSheetInventoryLine(models.Model):
    _name = 'costing.sheet.inventory.line'
    _description = 'Costing Sheet Inventory Line'

    costing_sheet_id = fields.Many2one('costing.sheet', string='Costing Sheet')
    product_id = fields.Many2one('product.product', string='Product')
    opening_qty = fields.Float(string='Opening Quantity')
    opening_rate = fields.Float(string='Opening Rate')
    opening_total = fields.Float(string='Opening Total')
    received_qty = fields.Float(string='Received Quantity')
    received_rate = fields.Float(string='Received Rate')
    received_total = fields.Float(string='Received Total')
    production_qty = fields.Float(string='Production Quantity')
    production_rate = fields.Float(string='Production Rate')
    production_total = fields.Float(string='Production Total')
    sales_qty = fields.Float(string='Sales Quantity')
    sales_rate = fields.Float(string='Sales Rate')
    sales_total = fields.Float(string='Sales Total')
    transfer_qty = fields.Float(string='Transfer Quantity')
    transfer_rate = fields.Float(string='Transfer Rate')
    transfer_total = fields.Float(string='Transfer Total')
    closing_qty = fields.Float(string='Closing Quantity')
    closing_rate = fields.Float(string='Closing Rate')
    closing_total = fields.Float(string='Closing Total')

    # @api.depends('costing_sheet_id.bull_station_id.warehouse_id', 'costing_sheet_id.from_date', 'product_id')
    def _compute_opening_qty(self):
        for record in self:
            if record.product_id:
                date_from = datetime.combine(record.costing_sheet_id.from_date, datetime.min.time())

                warehouse = record.costing_sheet_id.bull_station_id.warehouse_id
                opening_qty = record.product_id.with_context(warehouse=warehouse.id, to_date=date_from).qty_available

                record.opening_qty = opening_qty

                stock_valuation = self.env['stock.valuation.layer'].sudo().search([
                    ('product_id', '=', record.product_id.id),
                    ('create_date', '<=', date_from)])

                if stock_valuation:
                    stock_value = sum(stock_valuation.mapped('value'))
                    try:
                        rate = stock_value / opening_qty
                    except ZeroDivisionError:
                        rate = 0

                    record.opening_rate = rate
                    record.opening_total = stock_value

            else:
                record.opening_qty = 0
                record.opening_rate = 0
                record.opening_total = 0

    # @api.depends('costing_sheet_id.bull_station_id.warehouse_id', 'costing_sheet_id.from_date', 'costing_sheet_id.to_date', 'product_id')
    def _compute_received_qty(self):
        for record in self:
            date_from = datetime.combine(record.costing_sheet_id.from_date, datetime.min.time())
            date_to = datetime.combine(record.costing_sheet_id.to_date, datetime.max.time())
            other_bull_station = self.env['bull.station'].sudo().search([(
                'id', '!=', record.costing_sheet_id.bull_station_id.id)
            ], limit=1)

            other_warehouse = other_bull_station.warehouse_id

            if record.product_id:
                move_lines = self.env['stock.move.line'].sudo().search([
                    ('product_id', '=', record.product_id.id),
                    ('location_id.warehouse_id', '=', other_warehouse.id),
                    ('location_dest_id.warehouse_id', '=', record.costing_sheet_id.bull_station_id.warehouse_id.id),
                    ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')
                ])

                record.received_qty = sum(move_lines.mapped('quantity')) if move_lines else 0
                record.received_rate = record.opening_rate if record.opening_rate and record.received_qty > 0 else 0

                record.received_total = record.received_qty * record.received_rate if record.received_qty > 0 else 0

            else:
                record.received_qty = 0
                record.received_rate = 0
                record.received_total = 0

    # @api.depends('costing_sheet_id.bull_station_id.warehouse_id', 'costing_sheet_id.from_date', 'costing_sheet_id.to_date', 'product_id')
    def _compute_production_qty(self):
        for record in self:
            date_from = datetime.combine(record.costing_sheet_id.from_date, datetime.min.time())
            date_to = datetime.combine(record.costing_sheet_id.to_date, datetime.max.time())
            this_bull_warehouse = record.costing_sheet_id.bull_station_id.warehouse_id

            if record.product_id:
                move_lines = self.env['stock.move.line'].sudo().search([
                    ('product_id', '=', record.product_id.id),
                    ('location_dest_id.warehouse_id', '=', this_bull_warehouse.id),
                    ("move_id.production_id", "!=", False),
                    ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')
                ])

                record.production_qty = sum(move_lines.mapped('quantity')) if move_lines else 0

            else:
                record.production_qty = 0

    # @api.depends('product_id', 'costing_sheet_id.costing_line_ids')
    def _compute_production_rate(self):
        for line in self:
            sheet = line.costing_sheet_id
            sheet_line = sheet.costing_line_ids.filtered(lambda l: l.product_id == line.product_id)

            if sheet_line:
                line.production_rate = sheet_line.cost
            else:
                total_cost = 0
                cost_types = line.env['cost.type'].sudo().search([])
                analytic_account_id = sheet.bull_station_id.analytic_account_id.id if sheet.bull_station_id else None

                for cost_type in cost_types:
                    if cost_type.code == 'BULL_FEED':
                        feed_lines = line.env['feed.delivery.line'].sudo().search([
                            ('feed_delivery_id.from_date', '>=', sheet.from_date),
                            ('feed_delivery_id.to_date', '<=', sheet.to_date),
                            ('feed_delivery_id.bull_station_id', '=', sheet.bull_station_id.id),
                            ('animal_id.straw_product_id', '=', line.product_id.id)
                        ])
                        total_feed_cost = sum(feed_lines.mapped('feed_cost'))
                        try:
                            cost = total_feed_cost / sheet.total_production
                        except ZeroDivisionError:
                            cost = 0
                        total_cost += cost
                        continue

                    cost_type_lines = cost_type.cost_type_line_ids.filtered(
                        lambda l: l.product_id.id == line.product_id.id)
                    has_cost_product = any(l.cost_product_id for l in cost_type_lines)

                    domain = [
                        ('account_id.cost_type_id', '=', cost_type.id),
                        ('date', '>=', sheet.from_date),
                        ('date', '<=', sheet.to_date),
                    ]

                    if analytic_account_id:
                        domain.append(
                            ("analytic_distribution", "ilike", str(sheet.bull_station_id.analytic_account_id.name)))

                    if has_cost_product:
                        cost_product_ids = cost_type_lines.mapped('cost_product_id').ids
                        domain.append(('product_id', 'in', cost_product_ids))

                    move_lines = line.env['account.move.line'].sudo().search(domain)
                    total_debit = sum(move_lines.mapped('debit'))
                    total_credit = sum(move_lines.mapped('credit'))
                    try:
                        cost = abs(total_debit - total_credit) / sheet.total_production
                    except ZeroDivisionError:
                        cost = 0

                    total_cost += cost

                depreciation = sheet.costing_line_ids.filtered(
                    lambda l: l.product_id == line.product_id).depreciation_on_bull
                total_cost += depreciation

                line.production_rate = total_cost

    # @api.depends('production_qty', 'production_rate')
    def _compute_production_total(self):
        for line in self:
            if line.production_qty and line.production_rate:
                line.production_total = line.production_qty * line.production_rate
            else:
                line.production_total = 0

#     @api.depends('costing_sheet_id.bull_station_id.warehouse_id', 'costing_sheet_id.from_date',
#                  'costing_sheet_id.to_date', 'product_id', 'opening_total', 'production_total', 'opening_qty',
#                  'production_qty', 'received_qty')
    def _compute_sales_qty(self):
        for record in self:
            sale_lines = self.env['sale.order.line'].sudo().search([
                ('product_id', '=', record.product_id.id),
                ('order_id.date_order', '>=', record.costing_sheet_id.from_date),
                ('order_id.date_order', '<=', record.costing_sheet_id.to_date),
                ('order_id.state', 'in', ['sale', 'done'])
            ])
            total_sale = sum(sale_lines.mapped('product_uom_qty'))

            try:
                rate = (record.opening_total + record.production_total) / (
                            record.opening_qty + record.production_qty + record.received_qty)
            except ZeroDivisionError:
                rate = 0

            record.sales_qty = total_sale
            record.sales_rate = rate if total_sale > 0 else 0
            record.sales_total = total_sale * rate if total_sale > 0 else 0


    def _compute_transfer_qty(self):
        for record in self:
            date_from = datetime.combine(record.costing_sheet_id.from_date, datetime.min.time())
            date_to = datetime.combine(record.costing_sheet_id.to_date, datetime.max.time())
            other_bull_station = self.env['bull.station'].sudo().search([(
                'id', '!=', record.costing_sheet_id.bull_station_id.id)
            ], limit=1)

            other_warehouse = other_bull_station.warehouse_id

            if record.product_id:
                move_lines = self.env['stock.move.line'].sudo().search([
                    ('product_id', '=', record.product_id.id),
                    ('location_id.warehouse_id', '=', record.costing_sheet_id.bull_station_id.warehouse_id.id),
                    ('location_dest_id.warehouse_id', '=', other_warehouse.id),
                    ('date', '>=', date_from), ('date', '<=', date_to), ('state', '=', 'done')
                ])

                record.transfer_qty = sum(move_lines.mapped('quantity')) if move_lines else 0
                record.transfer_rate = record.production_rate if record.production_rate and record.transfer_qty > 0 else 0
                record.transfer_total = record.transfer_qty * record.transfer_rate if record.transfer_qty > 0 else 0
            else:
                record.transfer_qty = 0
                record.transfer_rate = 0
                record.transfer_total = 0

    def _compute_closing_qty(self):
        for record in self:
            record.closing_qty = record.opening_qty + record.production_qty + record.received_qty - record.transfer_qty - record.sales_qty
            record.closing_total = record.opening_total + record.production_total + record.received_total - record.transfer_total - record.sales_total
            try:
                record.closing_rate = record.closing_total / record.closing_qty
            except ZeroDivisionError:
                record.closing_rate = 0
