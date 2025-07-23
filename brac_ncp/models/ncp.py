from odoo import api, fields, models, _
from odoo.exceptions import UserError


class NCP(models.Model):
    _name = 'ncp.ncp'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'NCP'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    ncp_type = fields.Selection([('frozen_straw', 'Frozen Straw'), ('others', 'Others')], string="NCP Type",
                                tracking=True, help="Type of NCP")
    date = fields.Date(string="Date", required=True, tracking=True)
    animal_id = fields.Many2one('animal.profile', string="Animal", help="Bull of the NCP", tracking=True)
    animal_name = fields.Char(related="animal_id.animal_name", string="Animal Name")
    location_id = fields.Many2one('stock.location', string="Location", tracking=True)
    location_ids = fields.Many2many('stock.location', string="Locations", tracking=True)
    # location_domain_ids = fields.Many2many('stock.location')
    adjustment_location_id = fields.Many2one('stock.location', string="Adjustment Location", tracking=True, domain="[('id', 'in', adjustment_domain_ids)]")
    adjustment_domain_ids = fields.Many2many('stock.location', compute='_compute_adjustment_domain_ids')
    ncp_line_ids = fields.One2many('ncp.line', 'ncp_id', string="NCP Line")
    approval_subtype = fields.Selection([('asc', 'ASC'), ('lab', 'Lab'), ('supply_chain', 'Supply Chain')],
                                        string="Approval Type", tracking=True, default='lab')
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'ncp'), ('config_id.ncp_approval_subtype', '=', approval_subtype)]",
                                        readonly=True, help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].search(
                                            [('config_id.approval_type', '=', 'ncp'),
                                             ('config_id.ncp_approval_subtype', '=', self.approval_subtype)],
                                            order="sequence asc", limit=1))
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the ncp process is fully approved.")
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', readonly=True, default='draft', tracking=True)
    approval_history_line_ids = fields.One2many('ncp.approval.history', 'ncp_id', string="Approval History")
    is_adjusted = fields.Boolean(string="Is Adjusted", readonly=True, default=False)
    picking_id = fields.Many2one('stock.picking', string='Picking Ref')
    accounting_date = fields.Date(string="Accounting Date", tracking=True)
    total_quantity = fields.Float(string="Total Quantity", compute='_compute_total_quantity')
    picking_count = fields.Integer(string="Picking Count", compute='_compute_picking_count')

    @api.depends('ncp_type')
    def _compute_adjustment_domain_ids(self):
        for rec in self:
            if rec.ncp_type == 'frozen_straw':
                rec.adjustment_domain_ids = self.env['stock.location'].sudo().search(
                    [('is_semen_adjustment_location', '=', True)])
            else:
                rec.adjustment_domain_ids = self.env['stock.location'].sudo().search(
                    [('usage', '=', 'inventory'), ('is_semen_adjustment_location', '=', False)])

    def button_generate_ncp_lines(self):
        for rec in self:
            if rec.location_ids:
                rec.ncp_line_ids.unlink()

                quants = self.env['stock.quant'].sudo().search([
                    ('location_id', 'in', rec.location_ids.ids),
                    ('quantity', '>', 0)
                ])

                grouped_data = {}
                for quant in quants:
                    available_qty = quant.quantity - quant.reserved_quantity
                    if available_qty <= 0:
                        continue

                    key = (quant.product_id.id, quant.location_id.id)
                    grouped_data.setdefault(key, 0)
                    grouped_data[key] += available_qty

                lines = []
                for (product_id, location_id), quantity in grouped_data.items():
                    line_vals = {
                        'ncp_id': rec.id,
                        'product_id': product_id,
                        'location_id': location_id,
                        'quantity': quantity,
                    }
                    lines.append((0, 0, line_vals))

                if lines:
                    rec.write({'ncp_line_ids': lines})

    def _compute_picking_count(self):
        for rec in self:
            rec.picking_count = self.env['stock.picking'].sudo().search_count([('ncp_id', '=', rec.id)])

    @api.depends('ncp_line_ids')
    def _compute_total_quantity(self):
        for rec in self:
            if rec.ncp_line_ids:
                rec.total_quantity = sum(rec.ncp_line_ids.mapped('quantity'))
            else:
                rec.total_quantity = 0

    @api.onchange('approval_subtype')
    def onchange_approval_subtype(self):
        domain = [('config_id.approval_type', '=', 'ncp')]
        for rec in self:
            if rec.approval_subtype == 'asc':
                domain.append(('config_id.ncp_approval_subtype', '=', 'asc'))
            elif rec.approval_subtype == 'lab':
                domain.append(('config_id.ncp_approval_subtype', '=', 'lab'))
            elif rec.approval_subtype == 'supply_chain':
                domain.append(('config_id.ncp_approval_subtype', '=', 'supply_chain'))

            rec.approval_stage_id = self.env['approval.line'].sudo().search(domain, order='sequence', limit=1).id

    # @api.depends('approval_subtype')
    # def _compute_location_domain_ids(self):
    #     for rec in self:
    #         if rec.approval_subtype == 'asc':
    #             rec.location_domain_ids = self.env['stock.location'].sudo().search([('usage', '=', 'internal'),('is_damage_location', '=', True)])
    #         elif rec.approval_subtype == 'lab':
    #             rec.location_domain_ids = self.env['stock.location'].sudo().search([('usage', '=', 'internal'),('is_lab_location', '=', True)])
    #         elif rec.approval_subtype == 'supply_chain':
    #             rec.location_domain_ids = self.env['stock.location'].sudo().search([('usage', '=', 'internal')])
    #         else:
    #             rec.location_domain_ids = self.env['stock.location'].sudo().search([('usage', '=', 'internal')])

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('ncp.ncp') or 'New'
        return super(NCP, self).create(vals)

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['ncp.approval.history'].create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'ncp_id': self.id,
            'notes': notes
        })

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'ncp'),
            ('config_id.ncp_approval_subtype', '=', self.approval_subtype),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)

        if next_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        elif not next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self.write({
                'is_approved': True,
                'state': 'approved'
            })

    def action_sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id

        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'ncp'),
            ('config_id.ncp_approval_subtype', '=', self.approval_subtype),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))

        if previous_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'approval_pending'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def button_sent_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.sent.back.wizard.ncp',
            'view_id': self.env.ref('brac_ncp.sent_back_wizard_form').id,
            'target': 'new',
        }

    # def button_adjustment(self):
    #     source_location = self.location_id
    #     destination_location = self.env['stock.location'].sudo().search(
    #         [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1)
    #
    #     for line in self.ncp_line_ids:
    #         if not source_location:
    #             raise UserError(_("Please select location!"))
    #
    #         warehouse = self.location_id.warehouse_id
    #
    #         if self.ncp_type == 'frozen_straw':
    #             if not line.lot_id:
    #                 raise UserError(_("Please select a lot for straw products!"))
    #
    #             move_line_ids = [(0, 0, {
    #                 'product_id': line.product_id.id,
    #                 'location_id': source_location.id,
    #                 'location_dest_id': destination_location.id,
    #                 'quantity': line.quantity,
    #                 'lot_id': line.lot_id.id,
    #             })]
    #
    #             picking_vals = {
    #                 'move_line_ids': move_line_ids,
    #                 'location_id': source_location.id,
    #                 'location_dest_id': destination_location.id,
    #                 'picking_type_id': self.env['stock.picking.type'].sudo().search(
    #                     [('code', '=', 'internal'), ('warehouse_id', '=', warehouse.id)],
    #                     limit=1).id,
    #                 'origin': self.name,
    #                 'scheduled_date': fields.Date.context_today(self),
    #             }
    #
    #             picking = self.env['stock.picking'].sudo().create(picking_vals)
    #             picking.sudo().button_validate()
    #             picking.ncp_id = self.id
    #             self.picking_id = picking.id
    #             move_lines = self.env['stock.move.line'].sudo().search([('picking_id', '=', picking.id)])
    #             for move_line in move_lines:
    #                 move_line.is_ncp_move = True
    #
    #         elif self.ncp_type == 'others':
    #             move_lines = [(0, 0, {
    #                 'name': line.product_id.name,
    #                 'product_id': line.product_id.id,
    #                 'product_uom_qty': line.quantity,
    #                 'quantity': line.quantity,
    #                 'location_id': source_location.id,
    #                 'location_dest_id': destination_location.id,
    #                 'ncp_id': self.id
    #             })]
    #
    #             picking_vals = {
    #                 'move_ids_without_package': move_lines,
    #                 'location_id': source_location.id,
    #                 'location_dest_id': destination_location.id,
    #                 'picking_type_id': self.env['stock.picking.type'].sudo().search(
    #                     [('code', '=', 'internal'), ('warehouse_id', '=', warehouse.id)],
    #                     limit=1).id,
    #                 'origin': self.name,
    #                 'scheduled_date': fields.Date.context_today(self),
    #             }
    #
    #             picking = self.env['stock.picking'].sudo().create(picking_vals)
    #             picking.sudo().button_validate()
    #             picking.ncp_id = self.id
    #             self.picking_id = picking.id
    #             move_lines = self.env['stock.move.line'].sudo().search([('picking_id', '=', picking.id)])
    #             for move_line in move_lines:
    #                 move_line.is_ncp_move = True
    #
    #     self.is_adjusted = True

    def button_adjustment(self):
        if not self.accounting_date:
            raise UserError(_("Please select an accounting date!"))

        if not self.adjustment_location_id:
            raise UserError(_("Please select an adjustment location!"))

        for line in self.ncp_line_ids:
            warehouse = line.location_id.warehouse_id
            move_lines = [(0, 0, {
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_qty': line.quantity,
                'location_id': line.location_id.id,
                'location_dest_id': self.adjustment_location_id.id,
                'ncp_id': self.id
            })]

            picking_vals = {
                'move_ids_without_package': move_lines,
                # 'move_line_ids': move_line,
                'location_id': line.location_id.id,
                'location_dest_id': self.adjustment_location_id.id,
                'picking_type_id': self.env['stock.picking.type'].sudo().search(
                    [('code', '=', 'internal'), ('warehouse_id', '=', warehouse.id)],
                    limit=1).id,
                'origin': self.name,
                'scheduled_date': self.accounting_date,
                'ncp_id': self.id
            }

            picking = self.env['stock.picking'].sudo().create(picking_vals)
            for move_line in picking.move_line_ids:
                move_line.is_ncp_move = True

            picking.action_assign()
            picking.button_validate()




        self.is_adjusted = True

    # def _get_destination_location(self):
    #     return self.adjustment_location_id

    # def _validate_line(self, line):
    #     if self.ncp_type == 'frozen_straw' and not line.lot_id:
    #         raise UserError(_("Please select a lot for straw products!"))

    # def _create_adjustment_picking(self, line, source_location, destination_location):
    #     warehouse = source_location.warehouse_id
    #     picking_type_id = self._get_picking_type_id(warehouse)
    #
    #     move_data = self._prepare_others_move(line, source_location, destination_location)
    #     picking_vals = self._prepare_picking_vals(move_data, source_location, destination_location, picking_type_id)
    #
    #     return self.env['stock.picking'].sudo().create(picking_vals)

    # def _get_picking_type_id(self, warehouse):
    #     return self.env['stock.picking.type'].sudo().search(
    #         [('code', '=', 'internal'), ('warehouse_id', '=', warehouse.id)], limit=1).id

    # def _prepare_frozen_straw_move_line(self, line, source_location, destination_location):
    #     return [(0, 0, {
    #         'product_id': line.product_id.id,
    #         'location_id': source_location.id,
    #         'location_dest_id': destination_location.id,
    #         'product_uom_qty': line.quantity,
    #         'quantity': line.quantity,
    #         # 'lot_id': line.lot_id.id,
    #     })]

    # def _prepare_others_move(self, line, source_location, destination_location):
    #     return [(0, 0, {
    #         'name': line.product_id.name,
    #         'product_id': line.product_id.id,
    #         'product_uom_qty': line.quantity,
    #         'location_id': source_location.id,
    #         'location_dest_id': destination_location.id,
    #         'ncp_id': self.id
    #     })]

    # def _prepare_picking_vals(self, move_data, source_location, destination_location, picking_type_id):
    #     return {
    #         'move_ids_without_package': move_data if move_data else [],
    #         # 'move_line_ids': move_data if self.ncp_type == 'frozen_straw' else [],
    #         'location_id': source_location.id,
    #         'location_dest_id': destination_location.id,
    #         'picking_type_id': picking_type_id,
    #         'origin': self.name,
    #         'scheduled_date': self.accounting_date,
    #         'ncp_id': self.id,
    #     }

    # def _link_picking_to_ncp(self, picking):
    #     picking.ncp_id = self.id
    #     self.picking_id = picking.id
    #
    #     move_lines = self.env['stock.move.line'].sudo().search([('picking_id', '=', picking.id)])
    #     for move_line in move_lines:
    #         move_line.is_ncp_move = True

    # def _update_journal_entries(self, picking):
    #     for move in picking.move_ids_without_package:
    #         account_move = self.env['account.move'].sudo().search([('stock_move_id', '=', move.id)], limit=1)
    #         if account_move:
    #             account_move.write({'date': self.accounting_date})

    def action_view_ncp_picking(self):
        self.ensure_one()
        action = {
            'name': _('Stock Picking'),
            'type': 'ir.actions.act_window',
            'res_model': 'stock.picking',
            'view_mode': 'tree,form',
            'domain': [('ncp_id', '=', self.id)],
            'context': dict(self._context, create=False),
        }
        return action


class NCPLine(models.Model):
    _name = 'ncp.line'
    _description = 'NCP Line'

    name = fields.Char(string="Reference", readonly=True, copy=False)
    ncp_id = fields.Many2one('ncp.ncp', string="NCP")
    location_id = fields.Many2one('stock.location', string="Location", help="Location of the NCP")
    product_id = fields.Many2one('product.product', string="Product", help="Product of the NCP",
                                 domain="[('id', 'in', product_domain_ids)]")
    lot_id = fields.Many2one('stock.lot', string='Lot', domain="[('product_id', '=', product_id)]",
                             help='Lot of the straw you want to select for NCP')
    quantity = fields.Integer(string="Quantity", help="Quantity of the NCP")
    uom_id = fields.Many2one('uom.uom', string="UoM", related="product_id.uom_id", help="UoM of the NCP")
    remarks = fields.Text(string="Cause of NCP", help="Cause of the NCP")
    product_domain_ids = fields.Many2many('product.product', compute='_compute_product_domain_ids')
    current_stock = fields.Float(string="Current Stock", compute='_compute_current_stock')

    @api.depends('product_id', 'location_id')
    def _compute_current_stock(self):
        for rec in self:
            if rec.location_id and rec.product_id:
                quant = self.env['stock.quant'].sudo().search(
                    [('product_id', '=', rec.product_id.id), ('location_id', '=', rec.location_id.id)])
                on_hand_quantity = sum(quant.mapped('quantity'))
                reserved_quantity = sum(quant.mapped('reserved_quantity'))

                rec.current_stock = on_hand_quantity - reserved_quantity
            else:
                rec.current_stock = 0

    @api.depends('ncp_id.ncp_type')
    def _compute_product_domain_ids(self):
        for rec in self:
            ncp_id = rec.ncp_id or self.env.context.get('default_ncp_id')

            if ncp_id and ncp_id.ncp_type:
                if ncp_id.ncp_type == 'frozen_straw':
                    rec.product_domain_ids = self.env['product.product'].sudo().search([('is_eligible_jss', '=', True)])
                elif ncp_id.ncp_type == 'others':
                    rec.product_domain_ids = self.env['product.product'].sudo().search(
                        [('is_eligible_jss', '=', False)])
                else:
                    rec.product_domain_ids = self.env['product.product'].sudo().search([])
            else:
                rec.product_domain_ids = self.env['product.product'].sudo().search([])


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    ncp_id = fields.Many2one('ncp.ncp', string="NCP")
