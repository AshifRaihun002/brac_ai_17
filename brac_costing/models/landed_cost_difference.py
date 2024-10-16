

from odoo import fields, models, api, _

SPLIT_METHOD = [
    ('equal', 'Equal'),
    ('by_quantity', 'By Quantity'),
    ('by_current_cost_price', 'By Current Cost'),
    ('by_weight', 'By Weight'),
    ('by_volume', 'By Volume'),
]

class LandCostDiff(models.Model):
    _name = "landed.cost.difference"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Landed Cost Difference"


    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)
    manufacturing_ids =  fields.Many2many('mrp.production',
                                          string="Manufacturing Order",
                                          )
    cost_lines = fields.One2many(
        'diff.landed.cost.lines', 'cost_id', 'Cost Lines',
        copy=True)
    # stage_id = fields.Many2one(
    #     comodel_name='stage',
    #     string='Stage',
    #     default='draft'
    # )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('applied', 'Applied'),
            ('done', 'Done'),
            ('canceled', 'Canceled'),
        ],
        string="Stage",
        default='draft',  # Default stage
        track_visibility='onchange',  # Optional: track changes for notifications
    )
    is_applied = fields.Boolean(string="Confirmed", default=False)

    @api.depends('date_from','date_to')
    def _compute_display_name(self):
        for rec in self:
            name = rec.date_from
            rec.display_name = name

    @api.onchange('date_from', 'date_to')
    def _onchange_manufacturing_ids(self):
        for record in self:
            # Clear the existing cost lines
            record.cost_lines = [(5, 0, 0)]

            # Define the domain for manufacturing orders
            domain = [('state', '=', 'done')]
            if record.date_from:
                domain.append(('date_start', '>=', record.date_from))
            if record.date_to:
                domain.append(('date_start', '<=', record.date_to))

            # Fetch manufacturing orders within the given date range
            record.manufacturing_ids = self.env['mrp.production'].search(domain)

            # Prepare cost lines ensuring unique product_id
            lines = []
            boms=[]
            total_planned_price_unit = 0.0

            processed_products = set()  # To track unique product_ids

            for manufacturing in record.manufacturing_ids:
                boms.append(manufacturing.bom_id.id)

                if manufacturing.bom_id:

                    for line in manufacturing.bom_id.cost_lines:
                        mo_ids = self.env['mrp.production'].search([('bom_id', '=', manufacturing.bom_id.id),
                                                                    ('state', 'in', ['done'])]).ids



                        # If product is already processed, only update manufacturing_ids
                        if line.product_id.id in processed_products:
                            # Find the existing line in 'lines' for the current product and update manufacturing_ids
                            for existing_line in lines:
                                if existing_line[2]['product_id'] == line.product_id.id:
                                    # Update manufacturing_ids by extending the list
                                    existing_line[2]['manufacturing_ids'].extend(mo_ids)
                                    existing_line[2]['planned_price_unit'] += line.price_unit*manufacturing.product_qty
                                    break
                        else:
                            # Create a new landed cost line with full details if product is not processed
                            lines.append((0, 0, {
                                'name': line.name or 'equal split',
                                'split_method': line.split_method or 'equal',
                                'planned_price_unit': line.price_unit*manufacturing.product_qty or 0.0,
                                'account_id': line.account_id.id,
                                'manufacturing_ids': mo_ids,
                                'product_id': line.product_id.id,
                            }))
                            # Mark product as processed
                            processed_products.add(line.product_id.id)
            # Set the unique cost lines
            record.cost_lines = lines

    def action_view_related_records(self):
        action = self.env["ir.actions.actions"]._for_xml_id("stock_landed_costs.action_stock_landed_cost")
        if action:
            # Set domain if you want to filter specific records
            action['domain'] = [('state', '=', 'draft')]  # Adjust based on your filtering needs
            # You can also add any context variables if needed
            action['context'] = {
                "default_some_field": self.id, # Adjust to any default value you need
                # "state": 'draft',
                "manufacturing_ids": self.manufacturing_ids
            }
            return action
        return {'type': 'ir.actions.act_window_close'}

    def button_apply_landed_cost_cancel(self):
       self.state = 'canceled'

    def button_apply_landed_cost(self):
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

        # Loop through each manufacturing order and its products to group them
        for mo, products in mo_product_map.items():
            # Sort the products to ensure consistent grouping
            products_tuple = tuple(sorted(products, key=lambda p: p.id))

            # If this product set already exists, add the manufacturing order to it
            if products_tuple in mo_groups:
                mo_groups[products_tuple].append(mo)
            else:
                mo_groups[products_tuple] = [mo]

        # Now, reverse the mapping so that MOs are the keys and products are the values
        final_groups = {}
        for product_tuple, mo_list in mo_groups.items():
            mo_tuple = tuple(sorted(mo_list, key=lambda m: m.id))
            final_groups[mo_tuple] = list(product_tuple)


        for mo_group, products in final_groups.items():
            # Prepare landed cost lines based on the grouped products
            cost_lines = []
            for product in products:
                cost = self.cost_lines.search([('cost_id','=', self.id),('product_id', '=', product.id)])
                cost_lines.append((0, 0, {
                    'product_id': product.id,
                    'name': cost.name,
                    'price_unit': cost.actual_price_unit - cost.planned_price_unit,
                    'split_method': 'by_quantity',
                }))

            # Create a landed cost record for the grouped MOs
            landed_cost = self.env['stock.landed.cost'].create({
                'target_model': 'manufacturing',
                'mrp_production_ids': [(6, 0, [mo.id for mo in mo_group])],
                'cost_lines': cost_lines,
            })

        self.state = 'applied'
        self.is_applied = 1

class BoMLandedCostLine(models.Model):
    _name = 'diff.landed.cost.lines'
    _description = 'BoM Landed Cost Line'

    name = fields.Char('Description')
    cost_id = fields.Many2one(
        'landed.cost.difference', 'BoM',
        required=True, ondelete='cascade')
    manufacturing_ids = fields.Many2many('mrp.production',string="Manufacturing Order",)
    product_id = fields.Many2one('product.product', 'Product', required=True)
    planned_price_unit = fields.Monetary('Planned Cost', required=True)
    actual_price_unit = fields.Monetary('Actual Cost', required=True)
    split_method = fields.Selection(
        SPLIT_METHOD,
        string='Split Method',
        required=True,
        help="Equal: Cost will be equally divided.\n"
             "By Quantity: Cost will be divided according to product's quantity.\n"
             "By Current cost: Cost will be divided according to product's current cost.\n"
             "By Weight: Cost will be divided depending on its weight.\n"
             "By Volume: Cost will be divided depending on its volume.")
    account_id = fields.Many2one('account.account', 'Account', domain=[('deprecated', '=', False)])
    currency_id = fields.Many2one('res.currency')

    @api.onchange('product_id')
    def onchange_product_id(self):
        self.name = self.product_id.name or ''
        self.split_method = self.product_id.product_tmpl_id.split_method_landed_cost or self.split_method or 'equal'
        self.planned_price_unit = self.product_id.standard_price or 0.0
        accounts_data = self.product_id.product_tmpl_id.get_product_accounts()
        self.account_id = accounts_data['stock_input']
