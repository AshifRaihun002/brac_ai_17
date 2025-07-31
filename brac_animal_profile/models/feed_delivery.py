from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_round


class FeedDelivery(models.Model):
    _name = 'feed.delivery'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Feed Delivery"

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    from_date = fields.Date(string="From Date", required=True, help="From Date of the Feed Delivery", tracking=True)
    to_date = fields.Date(string="To Date", required=True, help="To Date of the Feed Delivery", tracking=True)
    days = fields.Float(string="Days", compute="_compute_days", help="Days between From Date and To Date")
    bull_station_id = fields.Many2one('bull.station', string='Bull Station', required=True, tracking=True)
    shed_ids = fields.Many2many('animal.shed', string="Shed", help="Shed of the Animal", tracking=True)
    stage = fields.Selection([('quarantine', 'Quarantine'),
                              ('rearing', 'Rearing'),
                              ('trial', 'Trial'),
                              ('production', 'Production'),
                              ('isolation', 'Isolation'),
                              ('dry', 'Dry'),
                              ('lactating', 'Lactating')], string="Stage", tracking=True)
    is_delivered = fields.Boolean(string='Is Delivered', default=False, readonly=True)
    feed_delivery_line_ids = fields.One2many('feed.delivery.line', 'feed_delivery_id', string="Feed Delivery Line")
    picking_id = fields.Many2one('stock.picking', string='Picking Ref')
    state = fields.Selection([('draft', 'Draft'), ('delivered', 'Delivered')], string='Status', readonly=True,
                             default='draft')
    bull_warehouse_id = fields.Many2one('stock.warehouse', related='bull_station_id.warehouse_id')
    location_id = fields.Many2one('stock.location', string="Location", tracking=True,
                                  domain="[('warehouse_id', '=', bull_warehouse_id), ('usage', '=', 'internal')]")
    adjustment_location_id = fields.Many2one('stock.location', string="Adjustment Location", tracking=True)

    @api.model
    def create(self, values):
        values['name'] = self.env['ir.sequence'].next_by_code('feed.delivery') or _('New')
        return super(FeedDelivery, self).create(values)

    @api.depends('from_date', 'to_date')
    def _compute_days(self):
        for record in self:
            if record.from_date and record.to_date:
                date_start = fields.Datetime.from_string(record.from_date)
                date_end = fields.Datetime.from_string(record.to_date)
                record.days = abs((date_end - date_start).days) + 1
            else:
                record.days = 0

    def button_generate_delivery_lines(self):
        self.ensure_one()
        self.feed_delivery_line_ids.unlink()

        planning_records = self.env['feed.planning'].sudo().search([
            ('from_date', '<=', self.from_date),
            ('to_date', '>=', self.to_date),
            ('bull_station_id', '=', self.bull_station_id.id), ('state', '=', 'confirm')
        ])

        if not planning_records:
            raise UserError(_('There is no planning for this date range selected. Please ensure there is a planning '
                              'made for the selected date range!'))

        for planning in planning_records:
            for planning_line in planning.feeding_planning_line_ids:
                if self.stage and planning_line.animal_id.state != self.stage:
                    # Skip animals that do not match the selected stage
                    continue

                delivery_line_vals = {
                    'feed_delivery_id': self.id,
                    'animal_id': planning_line.animal_id.id,
                    'product_id': planning_line.product_id.id,
                    'quantity': planning_line.quantity * self.days,
                    'uom_id': planning_line.uom_id.id,
                }
                self.env['feed.delivery.line'].sudo().create(delivery_line_vals)

    def button_delivery_feed(self):
        if not self.feed_delivery_line_ids:
            raise UserError(_("No delivery line is added for delivery!"))

        source_warehouse = self.bull_station_id.warehouse_id
        destination_location = self.adjustment_location_id

        picking_vals = {
            'origin': self.name,
            'scheduled_date': fields.Date.context_today(self),
            'location_id': self.location_id.id,
            'location_dest_id': destination_location.id,
            'feed_delivery_id': self.id,
            'picking_type_id': self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'internal'), ('warehouse_id', '=', source_warehouse.id)], limit=1).id,
            'move_ids_without_package': [(0, 0, {
                'name': 'Feed Delivery Line',
                'product_id': line.product_id.id,
                'product_uom_qty': float_round(line.quantity, precision_rounding=line.uom_id.rounding, rounding_method='HALF-UP'),
                'quantity': float_round(line.quantity, precision_rounding=line.uom_id.rounding, rounding_method='HALF-UP'),
                'location_id': self.location_id.id,
                'location_dest_id': destination_location.id,
                'feed_delivery_line_id': line.id,
                'feed_delivery_id': self.id
            }) for line in self.feed_delivery_line_ids]
        }

        picking = self.env['stock.picking'].sudo().create(picking_vals)
        picking.sudo().button_validate()

        self.picking_id = picking.id
        self.sudo().write({'is_delivered': True,
                           'state': 'delivered'})

        for line in self.feed_delivery_line_ids:
            moves = self.env['stock.move'].sudo().search([('feed_delivery_line_id', '=', line.id)])
            for move in moves:
                line.stock_move_id = move.id
            if line.product_id and line.quantity:
                line.feed_cost = line.product_id.standard_price * line.quantity

        self.action_post_journal_entry()

    def action_post_journal_entry(self):
        account_moves = self.env['account.move'].sudo().search([
            ("stock_move_id", "in", self.mapped("feed_delivery_line_ids.stock_move_id").ids),
            ("state", "=", "posted"),
        ])

        for feed_delivery_line in self.feed_delivery_line_ids:
            # Filter account.move related to the stock_move_id of this line
            account_move = account_moves.filtered(lambda m: m.stock_move_id == feed_delivery_line.stock_move_id)
            if account_move:
                # Copy the account move to create a new journal entry
                new_move = account_move.copy({
                    "name": "/",
                    "date": fields.Date.context_today(self),
                    "ref": self.name,
                    "feed_delivery_id": self.id,
                })

                # Update accounts for the new move
                credit_acc = account_move.line_ids.filtered(lambda line: line.debit > 0).account_id

                for line in new_move.line_ids:
                    if line.credit > 0:
                        line.account_id = credit_acc.id
                        line.analytic_distribution = {self.bull_station_id.analytic_account_id.id: 100}
                    else:
                        product = feed_delivery_line.product_id
                        expense_account = product.property_account_expense_id or \
                                          product.categ_id.property_account_expense_categ_id
                        line.account_id = expense_account.id
                        line.analytic_distribution = {self.bull_station_id.analytic_account_id.id: 100}

                # Assign the newly created move to the corresponding feed delivery line
                feed_delivery_line.account_move_id = new_move.id
                new_move.action_post()

    # def action_post_journal_entry(self):
    #     self.ensure_one()
    #     if not self.is_delivered:
    #         raise UserError(_("Feed must be delivered before posting journal entries!"))
    #
    #     for line in self.feed_delivery_line_ids:
    #         product = line.product_id
    #         product_category = product.categ_id
    #
    #         # Check product and category constraints
    #         if (
    #                 product.type == 'product'  # Storable
    #                 and product.standard_price > 0  # Cost Price > 0
    #                 and product_category.property_cost_method == 'average'  # Cost Method = AVCO
    #                 and product_category.property_valuation == 'real_time'  # Valuation = Automated
    #         ):
    #             amount = product.standard_price * line.quantity  # Cost Price * Quantity
    #             accounts_data = product.product_tmpl_id.get_product_accounts()
    #             location = self.env['stock.location'].sudo().search([('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1)
    #             if location.valuation_in_account_id:
    #                 account = location.valuation_in_account_id
    #             else:
    #                 account = accounts_data['stock_output']
    #             expense_account = product.property_account_expense_id or product.categ_id.property_account_expense_categ_id
    #
    #             # Create Journal Entry
    #             journal_entry_vals = {
    #                 'date': fields.Date.context_today(self),
    #                 'ref': f"{self.name} - {product.name}",
    #                 'company_id': self.env.company.id,
    #                 'journal_id': self.env['account.journal'].sudo().search(
    #                     [('code', '=', 'STJ'), ('company_id', '=', self.env.company.id), ('type', '=', 'general')],
    #                     limit=1).id,
    #                 'line_ids': [
    #                     (0, 0, {
    #                         'account_id': expense_account.id,
    #                         'name': f"Inventory Adjustment for {self.name} - {product.name}",
    #                         'debit': amount,
    #                         'credit': 0.0,
    #                         'analytic_distribution': {self.bull_station_id.analytic_account_id.id: 100}
    #                     }),
    #                     (0, 0, {
    #                         'account_id': account.id,
    #                         'name': f"Inventory Adjustment for {self.name} - {product.name}",
    #                         'debit': 0.0,
    #                         'credit': amount,
    #                         'analytic_distribution': {self.bull_station_id.analytic_account_id.id: 100}
    #                     }),
    #                 ],
    #             }
    #
    #             move = self.env['account.move'].sudo().create(journal_entry_vals)
    #             move.action_post()  # Post the journal entry


class FeedDeliveryLine(models.Model):
    _name = 'feed.delivery.line'
    _description = "Feed Delivery Line"

    feed_delivery_id = fields.Many2one('feed.delivery', string="Feed Delivery")
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True, help="Animal ID of the Animal")
    animal_name = fields.Char(related="animal_id.animal_name", string="Name", help="Name of the Animal")
    bull_station_id = fields.Many2one('bull.station', related='animal_id.bull_station_id', string="Bull Station")
    blood_percentage_id = fields.Many2one('blood.percentage', related='animal_id.blood_percentage_id',
                                          string="Blood Percentage")
    breed_id = fields.Many2one('animal.breed', related="animal_id.breed_id", string="Breed", help="Breed of the Animal")
    shed_id = fields.Many2one('animal.shed', related="animal_id.shed_id", string="Shed", help="Shed of the Animal")
    stage = fields.Selection(related="animal_id.state", string="Stage", help="Stage of the Animal")
    product_id = fields.Many2one('product.product', string="Product", required=True, help="Feed you want to Delivery")
    quantity = fields.Float(string="Quantity", required=True, help="Quantity of the Feed", digits=(16, 3))
    uom_id = fields.Many2one('uom.uom', string="UoM", required=True, help="UoM of the Feed")
    stock_move_id = fields.Many2one('stock.move', string="Stock Move")
    account_move_id = fields.Many2one('account.move', string="Account Move")
    cost = fields.Monetary(related='account_move_id.amount_total', string="Cost", help="Cost of the Feed")
    feed_cost = fields.Float(string="Feed Cost", help="Cost of the Feed", store=True)
    currency_id = fields.Many2one('res.currency', string="Currency")

    # @api.depends('product_id', 'quantity', 'product_id.standard_price', 'feed_delivery_id.state')
    # def _compute_feed_cost(self):
    #     for line in self:
    #         if line.feed_delivery_id.state == 'delivered':
    #             if line.product_id and line.quantity:
    #                 line.feed_cost = line.product_id.standard_price * line.quantity
    #         else:
    #             line.feed_cost = 0


class AccountMove(models.Model):
    _inherit = 'account.move'

    feed_delivery_id = fields.Many2one('feed.delivery', string="Feed Delivery Ref")
