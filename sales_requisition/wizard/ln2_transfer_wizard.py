from odoo import api, fields, models, _
from odoo.exceptions import UserError


class Ln2TransferWizard(models.TransientModel):
    _name = 'ln2.transfer.wizard'
    _description = 'LN2 Transfer Wizard'

    distribution_ids = fields.Many2many('transfer.distribution', string='Distribution')
    wizard_line_ids = fields.One2many('ln2.transfer.wizard.line', 'wizard_id')

    @api.model
    def default_get(self, fields):
        res = super(Ln2TransferWizard, self).default_get(fields)

        # Retrieve active distribution records from the context
        active_ids = self.env.context.get('active_ids', [])
        if not active_ids:
            return res

        # Set the selected distributions in the wizard
        res['distribution_ids'] = [(6, 0, active_ids)]

        # Generate wizard line items based on the selected distributions
        wizard_lines = []
        distributions = self.env['transfer.distribution'].sudo().browse(active_ids)

        for distribution in distributions:
            for line in distribution.distribution_line_ids:
                # Build each line item for the wizard
                wizard_line = {
                    'product_id': line.product_id.id,
                    'quantity': line.demand_quantity,
                    'asc_id': line.asc_id.id,
                    'distribution_id': distribution.id,
                    'distribution_line_id': line.id,
                }
                wizard_lines.append((0, 0, wizard_line))

        # Set the wizard_line_ids field with the generated lines
        res['wizard_line_ids'] = wizard_lines

        return res

    def button_generate_ln2_transfer(self):
        # Validate that all distributions have bull_warehouse_id, source_location, and delivery_agent_location_id selected
        for distribution in self.distribution_ids:
            if not distribution.bull_warehouse_id:
                raise UserError(_('Please select a Bull Warehouse for the distribution: %s.') % distribution.name)
            if not distribution.source_location:
                raise UserError(_('Please select a Source Location for the distribution: %s.') % distribution.name)
            if not distribution.delivery_agent_location_id:
                raise UserError(
                    _('Please select a Delivery Agent Location for the distribution: %s.') % distribution.name)

        # Group by both bull_warehouse_id and delivery_agent_location_id
        location_groups = {}
        for line in self.wizard_line_ids:
            bull_warehouse = line.distribution_id.bull_warehouse_id.id
            source_location = line.distribution_id.bull_warehouse_id.lot_stock_id.id
            destination_location = line.distribution_id.delivery_agent_location_id.id
            distribution_id = line.distribution_id.id

            # Use a tuple of (bull_warehouse, destination_location) as the key
            location_key = (bull_warehouse, destination_location)
            if location_key not in location_groups:
                location_groups[location_key] = {
                    'distributions': {},
                    'source_location': source_location,
                    'lines': []
                }

            # Store each line under its distribution ID within the grouped locations
            location_groups[location_key]['distributions'].setdefault(distribution_id, []).append(line)
            location_groups[location_key]['lines'].append(line)

        pickings = self.env['stock.picking']
        for (bull_warehouse, destination_location), data in location_groups.items():
            source_location_id = data['source_location']
            picking_lines = []
            distribution_ids = list(data['distributions'].keys())

            # Prepare picking lines based on grouped lines
            for line in data['lines']:
                picking_lines.append((0, 0, {
                    'name': line.product_id.name,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.quantity,
                    'quantity': line.quantity,
                    'location_id': source_location_id,
                    'location_dest_id': destination_location,
                }))

            # Create a single picking for all distributions in this group
            first_distribution = self.env['transfer.distribution'].browse(distribution_ids[0])
            picking_vals = {
                'location_id': source_location_id,
                'location_dest_id': destination_location,
                'picking_type_id': self.env['stock.picking.type'].sudo().search(
                    [('code', '=', 'internal'), ('warehouse_id', '=', first_distribution.bull_warehouse_id.id)],
                    limit=1).id,
                'move_ids_without_package': picking_lines,
                'transfer_id': first_distribution.id,  # Link to the first distribution as reference
                'origin': ', '.join([d.name for d in self.env['transfer.distribution'].browse(distribution_ids)]),
                'scheduled_date': fields.Date.context_today(self),
            }
            picking = self.env['stock.picking'].sudo().create(picking_vals)
            pickings |= picking  # Add created picking to the list

            # Assign the created picking to all distributions in this group
            for distribution_id in distribution_ids:
                distribution = self.env['transfer.distribution'].browse(distribution_id)
                distribution.picking_id = picking.id

        # Return action to display generated pickings in tree and form views
        return {
            'name': _('Generated Stock Pickings'),
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'domain': [('id', 'in', pickings.ids)],
            'type': 'ir.actions.act_window',
            'context': self.env.context,
        }


class Ln2TransferWizardLine(models.TransientModel):
    _name = 'ln2.transfer.wizard.line'
    _description = 'LN2 Transfer Wizard Line'

    wizard_id = fields.Many2one('ln2.transfer.wizard')
    product_id = fields.Many2one('product.product', string='Product')
    uom_id = fields.Many2one('uom.uom', related='product_id.uom_id', string='UoM')
    quantity = fields.Float(string='Quantity')
    asc_id = fields.Many2one('misl.area.sales.center', string='ASC')
    zone_id = fields.Many2one('misl.zone', related='asc_id.zone_id', store=True, string='Zone')
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', related='asc_id.roadmap_id', store=True)
    region_id = fields.Many2one('misl.region', string="Region", related='asc_id.region_id', store=True)
    distribution_id = fields.Many2one('transfer.distribution', string='Distribution Ref')
    distribution_line_id = fields.Many2one('transfer.distribution.line', string='Distribution Line Ref')
