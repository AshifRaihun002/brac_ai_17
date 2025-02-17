from odoo import api, fields, models, _
from odoo.exceptions import UserError


class DistributionWizard(models.TransientModel):
    _name = 'distribution.wizard'
    _description = 'Distribution Wizard'

    semen_requisition_ids = fields.Many2many('sales.requisition', string='Semen Requisitions')
    wizard_line_ids = fields.One2many('distribution.wizard.line', 'wizard_id')

    @api.model
    def default_get(self, fields):
        # Get the default values from the superclass
        res = super(DistributionWizard, self).default_get(fields)

        # Get the active_ids from the context
        active_ids = self.env.context.get('active_ids', [])
        if not active_ids:
            return res

        # Set the selected semen requisitions in the wizard
        res['semen_requisition_ids'] = [(6, 0, active_ids)]

        # Generate wizard line items based on the selected requisitions
        wizard_lines = []
        requisitions = self.env['sales.requisition'].sudo().browse(active_ids)
        for requisition in requisitions:
            for line in requisition.requisition_line_ids:
                remaining_qty = line.product_qty - line.distribution_qty
                if remaining_qty > 0:
                    wizard_line = {
                        'product_tmpl_id': line.product_id.id,
                        'qty': remaining_qty,
                        'price_unit': line.price_unit,
                        'total_price': line.price_subtotal,
                        'asc_id': requisition.asc_id.id,
                        'requisition_id': requisition.id,
                        'requisition_line_id': line.id,
                    }
                    wizard_lines.append((0, 0, wizard_line))

        # Set the wizard_line_ids field with the generated lines
        res['wizard_line_ids'] = wizard_lines

        return res

    # @api.onchange('semen_requisition_ids')
    # def _onchange_semen_requisition_ids(self):
    #     """Updates the wizard lines based on the selected semen requisitions."""
    #     # Clear the existing wizard lines
    #     self.wizard_line_ids = [(5, 0, 0)]
    #
    #     # Generate new wizard lines based on the selected requisitions
    #     if self.semen_requisition_ids:
    #         wizard_lines = []
    #         for requisition in self.semen_requisition_ids:
    #             for line in requisition.requisition_line_ids:
    #                 # Create a wizard line based on each requisition line
    #                 wizard_line = {
    #                     'product_id': line.product_id.id,
    #                     'qty': line.product_qty,
    #                     'price_unit': line.price_unit,
    #                     'total_price': line.price_subtotal,
    #                     'asc_id': requisition.asc_id.id,
    #                     'requisition_id': requisition.id,
    #                     'requisition_line_id': line.id,
    #                 }
    #                 wizard_lines.append((0, 0, wizard_line))
    #
    #         # Set the new wizard lines
    #         self.wizard_line_ids = wizard_lines

    def button_generate_da_distribution(self):
        if not self.semen_requisition_ids:
            raise UserError(_("Please select at least one requisition to generate the distribution."))

        roadmap_ids = self.wizard_line_ids.mapped('roadmap_id')
        if len(roadmap_ids) > 1:
            raise UserError(
                _("All distribution lines must have the same roadmap. Please adjust the lines and try again."))

            # Prepare distribution line values based on wizard line values
        distribution_lines = []
        for line in self.wizard_line_ids:
            sales_requisition_line = line.requisition_line_id
            if sales_requisition_line:
                # sales_requisition_line.distribution_qty += line.distribution_qty
                # sales_requisition_line.remaining_qty = sales_requisition_line.product_qty - sales_requisition_line.distribution_qty

                distribution_line = {
                    'product_id': line.product_id.id,
                    'demand_quantity': line.distribution_qty,
                    'sales_price': line.price_unit,
                    'total_price': line.total_price,
                    'asc_id': line.asc_id.id,
                    'semen_requisition_id': line.requisition_id.id,
                    'semen_requisition_line_id': line.requisition_line_id.id

                }
                distribution_lines.append((0, 0, distribution_line))

        # Prepare distribution values to pre-fill the form
        distribution_vals = {
            'type': 'semen_distribution',  # Assuming the distribution type is 'semen_distribution'
            'semen_distribution_type': 'to_da',
            'distribution_line_ids': distribution_lines,
        }

        # Manually set the default values in the context
        context = {
            'default_type': distribution_vals.get('type'),
            'default_semen_distribution_type': distribution_vals.get('semen_distribution_type'),
            'default_distribution_line_ids': distribution_vals.get('distribution_line_ids')
        }

        # Return the action to open the transfer distribution form with the values pre-filled
        return {
            'name': _('Transfer Distribution'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'transfer.distribution',
            'context': context,
            'target': 'current',
        }


class DistributionWizardLine(models.TransientModel):
    _name = 'distribution.wizard.line'
    _description = 'Distribution Wizard Line'

    product_tmpl_id = fields.Many2one('product.template', string='Product Template')
    product_id = fields.Many2one('product.product', string='Product')
    uom_id = fields.Many2one('uom.uom', related='product_id.uom_id', string='UoM')
    qty = fields.Float(string='Quantity')
    location_id = fields.Many2one('stock.location', domain=[('usage', '=', 'internal')], string='Location')
    on_hand_qty = fields.Float(string='On Hand Qty', compute='_compute_on_hand_qty')
    distribution_qty = fields.Float(string='Distribution Qty')
    price_unit = fields.Float(string='Unit Price')
    total_price = fields.Float(string='Total Price')
    asc_id = fields.Many2one('misl.area.sales.center', string='ASC')
    asc_code = fields.Char(string='Asc Code', related='asc_id.code')
    zone_id = fields.Many2one('misl.zone', related='asc_id.zone_id', store=True, string='Zone')
    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', related='asc_id.roadmap_id', store=True)
    region_id = fields.Many2one('misl.region', string="Region", related='asc_id.region_id', store=True)
    requisition_id = fields.Many2one('sales.requisition', string='Requisition Ref')
    requisition_line_id = fields.Many2one('sales.requisition.line', string='Requisition Line Ref')
    wizard_id = fields.Many2one('distribution.wizard')
    remaining_qty = fields.Float(string='Remaining Qty', compute='_compute_remaining_qty')

    @api.depends('product_id', 'roadmap_id', 'location_id')
    def _compute_on_hand_qty(self):
        for rec in self:
            qty = 0
            if rec.product_id and rec.location_id and rec.roadmap_id:
                quant_lines = self.env['stock.quant'].sudo().search([
                    ('product_id', '=', rec.product_id.id),
                    ('roadmap_id', '=', rec.roadmap_id.id),
                    ('location_id', '=', rec.location_id.id)
                ])
                qty = sum(quant_line.quantity for quant_line in quant_lines)
            rec.on_hand_qty = qty

    @api.depends('qty', 'distribution_qty')
    def _compute_remaining_qty(self):
        for rec in self:
            if rec.qty or rec.distribution_qty:
                rec.remaining_qty = rec.qty - rec.distribution_qty
            else:
                rec.remaining_qty = 0

    @api.constrains('distribution_qty')
    def _check_distribution_qty(self):
        for rec in self:
            if rec.distribution_qty <= 0:
                raise UserError('Distribution quantity must be greater than 0')
