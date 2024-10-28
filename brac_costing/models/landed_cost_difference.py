

from odoo import fields, models, api, _

SPLIT_METHOD = [
    ('by_quantity', 'By Quantity')
]

class LandCostDiff(models.Model):
    _name = "landed.cost.difference"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Landed Cost Difference"

    name = fields.Char(
        'Name', default=lambda self: _('New'),
        copy=False, readonly=True, tracking=True)
    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)
    manufacturing_ids =  fields.Many2many('mrp.production',
                                          string="Manufacturing Order",
                                          )
    product_id = fields.Many2one('product.product', 'Product')
    cost_lines = fields.One2many(
        'diff.landed.cost.lines', 'cost_id', 'Cost Lines',
        copy=True)

    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('actual_cost', 'Actual Cost Applied'),
            ('landed_cost', 'Landed Cost Applied'),
            ('done', 'Done'),
            ('canceled', 'Canceled'),
        ],
        string="Status",
        default='draft',  # Default stage

    )
    is_applied = fields.Boolean(string="Confirmed", default=False)
    landed_cost_ids = fields.Many2many('stock.landed.cost', string='Landed Costs')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('landed.cost.difference')
        return super().create(vals_list)

    @api.onchange('date_from', 'date_to','product_id')
    def _onchange_manufacturing_ids(self):
        for record in self:
            if record.date_from and record.date_to:
                # Clear the existing cost lines
                record.cost_lines = [(5, 0, 0)]

                # Define the domain for manufacturing orders
                domain = [('state', '=', 'done')]
                domain.append(('date_start', '>=', record.date_from))
                domain.append(('date_start', '<=', record.date_to))
                if record.product_id:
                    domain.append(('product_id', '=', record.product_id.id))

                # Fetch manufacturing orders within the given date range
                record.manufacturing_ids = self.env['mrp.production'].search(domain)

                # Prepare cost lines ensuring unique product_id
                lines = []
                boms=[]
                total_planned_price_unit = 0.0

                processed_products = set()  # To track unique product_ids

                for manufacturing in record.manufacturing_ids:
                    bom = manufacturing.bom_id
                    if bom:
                        # Define domain to search for manufacturing orders based on BOM
                        domain = [('state', '=', 'done'), ('bom_id', '=', bom.id)]
                        mrp_orders = self.env['mrp.production'].search(domain)

                        for line in bom.cost_lines:
                            # Check if the product has already been processed
                            if line.product_id.id in processed_products:
                                # Find the existing line in 'lines' for the current product and update
                                for existing_line in lines:
                                    if existing_line[2]['product_id'] == line.product_id.id:
                                        # Update the manufacturing_ids by extending the list
                                        existing_line[2]['manufacturing_ids'].extend(mrp_orders.ids)
                                        existing_line[2]['bom_ids'].extend([bom.id])
                                        existing_line[2][
                                            'planned_price_unit'] += line.price_unit * manufacturing.product_qty
                                        existing_line[2]['manufactured_qty'] += sum(mrp_orders.mapped('product_qty'))
                                        break
                            else:
                                # If this product has not been processed yet, create a new landed cost line
                                lines.append((0, 0, {
                                    'name': line.name or 'equal split',
                                    'split_method': line.split_method or 'equal',
                                    'planned_price_unit': line.price_unit * manufacturing.product_qty or 0.0,
                                    'account_id': line.account_id.id,
                                    'manufacturing_ids': mrp_orders.ids,
                                    'manufactured_qty': sum(mrp_orders.mapped('product_qty')),
                                    'bom_ids': [bom.id],
                                    'product_id': line.product_id.id,
                                }))
                                # Mark the product as processed
                                processed_products.add(line.product_id.id)

                # Set the unique cost lines
                record.cost_lines = lines

    def apply_actual_cost(self):
        for line in self.cost_lines:
            acc = line.product_id.property_account_expense_id.id if line.product_id.property_account_expense_id else line.product_id.categ_id.property_account_expense_categ_id.id
            domain = [("account_id","=",acc),('date', '>=', self.date_from),('date', '<=', self.date_to),('move_id.state', '=', 'posted')]
            line.actual_price_unit=sum(self.env["account.move.line"].search(domain).mapped('debit'))
            self.state = 'actual_cost'



    def action_view_related_records(self):
        action = self.env["ir.actions.actions"]._for_xml_id("stock_landed_costs.action_stock_landed_cost")
        if action:
            action['domain'] = [('id', 'in', self.landed_cost_ids.ids)]
            action['context'] = dict(self._context, create=False)
            return action

    def button_apply_landed_cost_cancel(self):
       self.state = 'canceled'

    def create_landed_cost_diff(self):
        # Dictionary to group products by their associated manufacturing orders (MOs)
        mo_product_map = {}

        # Loop through cost lines to map products to their manufacturing orders (MOs)
        for record in self.cost_lines:
            product = record.product_id
            for mo in record.manufacturing_ids:
                # Group manufacturing orders by their products
                if mo in mo_product_map:
                    mo_product_map[mo].append(product)
                else:
                    mo_product_map[mo] = [product]

        # Now group manufacturing orders that share the same products
        mo_groups = {}
        for mo, products in mo_product_map.items():
            products_tuple = tuple(sorted(products, key=lambda p: p.id))
            if products_tuple in mo_groups:
                mo_groups[products_tuple].append(mo)
            else:
                mo_groups[products_tuple] = [mo]

        # Reverse the mapping so that MOs are the keys and products are the values
        final_groups = {}
        for product_tuple, mo_list in mo_groups.items():
            mo_tuple = tuple(sorted(mo_list, key=lambda m: m.id))
            final_groups[mo_tuple] = list(product_tuple)

        # Initialize a list to store created landed costs
        created_landed_costs = []

        for mo_group, products in final_groups.items():
            mo_group_list = list(mo_group)
            total_product_qty = sum([mo.product_qty for mo in mo_group_list])
            # Prepare landed cost lines based on the grouped products
            cost_lines = []
            for product in products:
                cost = self.cost_lines.search([('cost_id', '=', self.id), ('product_id', '=', product.id)])
                cost_lines.append((0, 0, {
                    'product_id': product.id,
                    'name': cost.name,
                    'price_unit': cost.actual_price_unit - cost.planned_price_unit,
                    'split_method': cost.split_method,
                    'account_id': cost.account_id.id
                }))
                increased = round((cost.actual_price_unit - cost.planned_price_unit)/(total_product_qty * len(cost.bom_ids.ids)),2)

                message = (
                    f"Price update for product '{product.name}' \n"
                    f"- New Price Unit (Difference): {increased}\n"
                    f"-Adjusted for Landed Cost Difference: {self.name}\n"
                )

                update_price_unit = cost.bom_ids
                #FIx
                for rec in update_price_unit.cost_lines:
                    if rec.product_id == product and rec.cost_id in cost.bom_ids:
                        rec.update({
                            'price_unit': rec.price_unit + increased
                        })
                        rec.cost_id.message_post(body=message,
                                                   subject="Price Unit Updated",
                                                   message_type="notification")

            # Create a landed cost record for the grouped MOs
            landed_cost = self.env['stock.landed.cost'].create({
                'target_model': 'manufacturing',
                'mrp_production_ids': [(6, 0, [mo.id for mo in mo_group])],
                'cost_lines': cost_lines,
            })
            landed_cost.button_validate()
            # Append the created landed cost to the list
            created_landed_costs.append(landed_cost.id)

        # Link the created landed cost records to the current record
        self.landed_cost_ids = [(6, 0, created_landed_costs)]



    def button_apply_landed_cost(self):

        self.create_landed_cost_diff()


        self.state = 'landed_cost'
        self.is_applied = 1



class BoMLandedCostLine(models.Model):
    _name = 'diff.landed.cost.lines'
    _description = 'BoM Landed Cost Line'

    name = fields.Char('Description')
    cost_id = fields.Many2one(
        'landed.cost.difference', 'BoM',
        required=True, ondelete='cascade')
    bom_ids = fields.Many2many('mrp.bom', 'BoM')
    manufacturing_ids = fields.Many2many('mrp.production',string="Manufacturing Order",)
    manufactured_qty = fields.Float(string="Manufacturing Qty",default=0.0)
    product_id = fields.Many2one('product.product', 'Product', required=True)
    planned_price_unit = fields.Monetary('Planned Cost', required=True)
    actual_price_unit = fields.Monetary('Actual Cost', required=True)
    split_method = fields.Selection(
        SPLIT_METHOD,
        string='Split Method',
        required=True,
        help="Equal: Cost will be equally divided.\n"
             "By Quantity: Cost will be divided according to product's quantity.")
    account_id = fields.Many2one('account.account', 'Account', domain=[('deprecated', '=', False)])
    currency_id = fields.Many2one('res.currency')

    @api.onchange('product_id')
    def onchange_product_id(self):
        self.name = self.product_id.name or ''
        self.split_method = self.product_id.product_tmpl_id.split_method_landed_cost or self.split_method or 'equal'
        self.planned_price_unit = self.product_id.standard_price or 0.0
        accounts_data = self.product_id.product_tmpl_id.get_product_accounts()
        self.account_id = accounts_data['stock_input']
