from odoo import models, fields, api, _
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

import logging

_logger = logging.getLogger(__name__)


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    damage_replacement_id = fields.Many2one('damage.replacement.request', string='Damage replacement')
    damage_replacement_type = fields.Selection([('replace', 'Replace'), ('return', 'Return')],
                                               string='Damage_replacement')

    # def write(self, vals):
    #     res = super(StockPicking, self).write(vals)
    #     if 'state' in vals and vals['state'] == 'done':
    #         # Update quantities when a stock picking is confirmed
    #         if self.damage_replacement_id:
    #             self.damage_replacement_id._update_line_quantities()
    #     return res

    def button_validate(self):
        res = super(StockPicking, self).button_validate()
        if self.damage_replacement_id:
            self.damage_replacement_id._update_line_quantities()
        return res


class StockMove(models.Model):
    _inherit = 'stock.move'

    damage_replacement_line_id = fields.Many2one('damage.replacement.request.line', string='Damage Management')
    damage_replacement_type = fields.Selection([('replace', 'Replace'), ('return', 'Return')],
                                               string='Damage Management Type')


class BullStationReturnWizard(models.TransientModel):
    _name = 'bull.station.return.wizard'
    _description = 'Wizard to Select Bull Station for Returning'

    bull_station_id = fields.Many2one('bull.station', string='Bull Station', help="Select the bull station for returning.")
    damage_location_id = fields.Many2one('stock.location', string='Damage Location')
    action_type = fields.Selection([('replace', 'Replace'), ('return', 'Return')], string='Action Type', required=True)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)

        active_ids = self.env.context.get("active_ids") or []
        if not active_ids:
            active_id = self.env.context.get("active_id")
            if active_id:
                active_ids = [active_id]

        if not active_ids:
            return res

        damage_replacements = self.env["damage.replacement.request"].sudo().browse(active_ids)

        asc_ids = damage_replacements.mapped("asc_id")
        if len(asc_ids) != 1:
            raise UserError(_("You can only return requests for one Area Sales Center (ASC) at a time."))

        asc = asc_ids[0]
        if not asc.damage_location_id:
            raise UserError(_("Please select a damage location for the area sales center %s") % asc.name)

        res["damage_location_id"] = asc.damage_location_id.id
        return res

    # @api.model
    # def default_get(self, fields_list):
    #     res = super().default_get(fields_list)
    #     damage_replacement_request = self.env['damage.replacement.request'].browse(self.env.context.get('active_id'))
    #     if not damage_replacement_request:
    #         return res
    #
    #     asc = damage_replacement_request.asc_id
    #     if not asc.damage_location_id:
    #         raise UserError(_(f"Please select a damage location for the area sales center {asc.name}"))
    #
    #     res["damage_location_id"] = asc.damage_location_id.id
    #
    #     return res

    def action_confirm(self):
        damage_replacements = self.env["damage.replacement.request"].browse(self.env.context.get("active_ids", []))
        if not damage_replacements:
            raise UserError(_("No active Damage Replacement records found."))

        pickings = self.env['stock.picking']
        for rec in damage_replacements:
            rec.bull_station_for_returning = self.bull_station_id
            if self.action_type == "replace":
                from_location_id = self.damage_location_id.id
                to_location_id = rec.asc_id.warehouse_id.lot_stock_id.id
                type_id = rec.asc_id.warehouse_id.int_type_id.id
                pickings |= rec._create_picking(from_location_id, to_location_id, type_id, action_type="replace")
            elif self.action_type == "return":
                from_location_id = rec.asc_id.warehouse_id.lot_stock_id.id
                to_location_id = self.damage_location_id.id
                type_id = rec.asc_id.warehouse_id.int_type_id.id
                pickings |= rec._create_picking(from_location_id, to_location_id, type_id, action_type="return")

        return {
            "type": "ir.actions.act_window",
            "name": _("Stock Pickings"),
            "res_model": "stock.picking",
            "view_mode": "tree,form",
            "domain": [("id", "in", pickings.ids)],
            "target": "current",
        }


    # def action_confirm(self):
    #     # Get the active damage replacement request record
    #     damage_replacement_request = self.env['damage.replacement.request'].browse(self.env.context.get('active_id'))
    #     if not damage_replacement_request:
    #         raise UserError(_("No active Damage Replacement record found."))
    #
    #     # Set the locations based on the selected bull station
    #     damage_replacement_request.bull_station_for_returning = self.bull_station_id
    #     if self.action_type == 'replace':
    #         from_location_id = self.damage_location_id.id
    #         to_location_id = damage_replacement_request.asc_id.warehouse_id.lot_stock_id.id
    #         type_id = damage_replacement_request.asc_id.warehouse_id.int_type_id.id
    #         return damage_replacement_request._create_picking(from_location_id=from_location_id,
    #                                                           to_location_id=to_location_id,
    #                                                           type_id=type_id, action_type='replace')
    #     if self.action_type == 'return':
    #         from_location_id = damage_replacement_request.asc_id.warehouse_id.lot_stock_id.id
    #         to_location_id = self.damage_location_id.id
    #         # to_location_id = self.bull_station_id.warehouse_id.wh_dmg_loc_id.id
    #         type_id = damage_replacement_request.asc_id.warehouse_id.int_type_id.id
    #         return damage_replacement_request._create_picking(from_location_id=from_location_id,
    #                                                           to_location_id=to_location_id,
    #                                                           type_id=type_id, action_type='return')


class DamageReplacement(models.Model):
    _name = 'damage.replacement.request'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Damage Replacement'

    name = fields.Char(string='Name', required=True, readonly=True, default='New')

    damage_replacement_lines = fields.One2many('damage.replacement.request.line', 'damage_replacement_id',
                                               string='Damage Replacement Lines')
    # distribution_id = fields.Many2one('transfer.distribution', string='Delivery')
    quantity = fields.Float(compute='_compute_quantity', store=True)
    damage_type = fields.Selection(
        [('damage_replacement_supply_chain', 'Supply Chain'), ('damage_replacement_delivery_agent', 'Delivery Agent'),
         ('damage_replacement_asc', 'Area Sales Center'),
         ('damage_replacement_aisp', 'AISP')], string='Damage Type', default='damage_replacement_supply_chain',
        required=True)
    date = fields.Date(string='Date', default=fields.Date.today())

    requested_by = fields.Many2one('res.users', string='Requested By', default=lambda self: self.env.user, )
    aisp_id = fields.Many2one('res.partner', string='AISP')
    aisp_brac_id = fields.Char(string="AISP ID", related='aisp_id.aisp_id')
    note = fields.Text(string='Note')
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)', store=True)
    region_id = fields.Many2one('misl.region', related='asc_id.region_id', string='Region', store=True)
    zone_id = fields.Many2one('misl.zone', related='asc_id.zone_id', string='Zone', store=True)
    asc_code = fields.Char('ASC Code', related='asc_id.code')
    asm = fields.Many2one('hr.employee', string='ASM', related='asc_id.asm_id')
    asm_id = fields.Char(string='ASM ID', related='asc_id.asm_id.employee_identification')
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')

    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved'),
                              ('cancel', 'Canceled')],
                             string='State', readonly=True, default='draft', tracking=True)

    # approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
    #                                     domain="[('config_id.approval_type', '=', damage_type)]",
    #                                     readonly=True, default=lambda self: self.env['approval.line'].search([
    #         ('config_id.approval_type', '=', self.damage_type)
    #     ], order='sequence', limit=1).id,
    #                                     help="Current approval stage.")
    approval_stage_id = fields.Many2one(
        'approval.line',
        string="Approval Stage",
        readonly=True,
        domain="[('config_id.approval_type', '=', damage_type)]",
        help="Current approval stage."
    )
    stock_picking_id = fields.Many2one('stock.picking', string='Stock Picking', readonly=True)
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the approval process is fully approved.")
    approval_history_line_ids = fields.One2many('damage.replacement.request.approval.history', 'damage_req_id',
                                                string="Approval History")

    bull_station_for_returning = fields.Many2one('bull.station', string='Bull Station for Returning')
    replaced_count = fields.Integer(string='Replaced Count', compute='_compute_replaced_count')
    returned_count = fields.Integer(string='Returned Count', compute='_compute_returned_count')
    is_fully_returned = fields.Boolean(string='Fully Returned')
    is_fully_replaced = fields.Boolean(string='Fully Replaced')
    delivery_agent_id = fields.Many2one('hr.employee', string='Distribution Assistant Name',
                                        help='Name of the Distribution Assistant', tracking=True,
                                        domain="[('is_delivery_agent', '=', True)]", )
    delivery_agent_location_id = fields.Many2one('stock.location', related='delivery_agent_id.delivery_location_id',
                                                 string='Distribution Assistant Location', tracking=True, store=True)
    return_status = fields.Selection([('pending', 'Pending'), ('partially_returned', 'Partially Returned'),
                                      ('fully_returned', 'Fully Returned')], string='Return Status', default='pending',
                                     compute='_compute_return_status',store=True)
    replace_status = fields.Selection([('pending', 'Pending'), ('partially_replaced', 'Partially Replaced'),
                                       ('fully_replaced', 'Fully Replaced')], string='Replace Status',
                                      default='pending',
                                      compute='_compute_replace_status',store=True)
    has_cancel_permission = fields.Boolean(string='Has Cancel Permission',
                                           default=lambda self: self.env.user.has_group('base.group_erp_manager'),
                                           compute='_compute_has_edit_permission')

    def generate_damage_return(self):
        if not self:
            raise UserError(_("No records selected."))

        asc_ids = self.mapped("asc_id").ids
        if not asc_ids or len(asc_ids) > 1:
            raise UserError(_("You can only return requests for one Area Sales Center (ASC) at a time."))

        asc = self[0].asc_id
        if not asc.damage_location_id:
            raise UserError(_("Please select a damage location for ASC %s") % asc.name)

        return {
            "type": "ir.actions.act_window",
            "name": _("Select Location for Return"),
            "res_model": "bull.station.return.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_action_type": "return",
                "default_damage_location_id": asc.damage_location_id.id,
                "active_ids": self.ids,
                "active_model": "damage.replacement.request",
            },
        }

    def _compute_has_edit_permission(self):
        for rec in self:
            if rec.env.user.has_group('base.group_erp_manager'):
                rec.has_cancel_permission = True
            else:
                if rec.state in ('approved', 'canceled'):
                    rec.has_cancel_permission = False
                else:
                    rec.has_cancel_permission = True

    @api.depends('damage_replacement_lines.replaced_quantity', 'damage_replacement_lines.quantity')
    def _compute_replace_status(self):
        for rec in self:
            # Check if all lines are fully replaced
            if all(line.replaced_quantity == line.quantity for line in rec.damage_replacement_lines):
                rec.replace_status = 'fully_replaced'
            # Check if any line is pending (replaced_quantity == 0)
            elif any(line.replaced_quantity == 0 for line in rec.damage_replacement_lines):
                rec.replace_status = 'pending'
            # If not fully replaced or pending, then it must be partially replaced
            else:
                rec.replace_status = 'partially_replaced'

    @api.depends('damage_replacement_lines.returned_quantity', 'damage_replacement_lines.quantity')
    def _compute_return_status(self):
        for rec in self:
            # Check if all lines are fully returned
            if all(line.returned_quantity == line.quantity for line in rec.damage_replacement_lines):
                rec.return_status = 'fully_returned'
            # Check if any line is pending (returned_quantity == 0)
            elif any(line.returned_quantity == 0 for line in rec.damage_replacement_lines):
                rec.return_status = 'pending'
            # If not fully returned or pending, then it must be partially returned
            else:
                rec.return_status = 'partially_returned'

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        domain = []
        if 'damage_type' in res:
            domain.append(('config_id.approval_type', '=', res['damage_type']))
        res['approval_stage_id'] = self.env['approval.line'].search(domain, order='sequence', limit=1).id
        return res

    def _update_line_quantities(self):
        """
        Method to update returned and replaced quantities based on confirmed stock moves.
        """
        for rec in self:
            # Initialize quantities
            for line in rec.damage_replacement_lines:
                line.returned_quantity = 0
                line.replaced_quantity = 0

            # Get all confirmed stock moves related to this damage replacement request
            stock_moves = self.env['stock.move'].sudo().search([
                ('damage_replacement_line_id', 'in', rec.damage_replacement_lines.ids),
                ('state', '=', 'done')
            ])

            # Calculate returned and replaced quantities
            for move in stock_moves:
                line = move.damage_replacement_line_id
                if not line:
                    continue

                if move.damage_replacement_type == 'return':
                    if line.returned_quantity + move.quantity > line.quantity:
                        raise ValidationError('Returned quantity cannot be greater than requested quantity.')
                    line.returned_quantity += move.quantity
                    if line.returned_quantity == line.quantity:
                        line.is_fully_returned = True
                elif move.damage_replacement_type == 'replace':
                    if line.replaced_quantity + move.quantity > line.quantity:
                        raise ValidationError('Replaced quantity cannot be greater than requested quantity.')
                    line.replaced_quantity += move.quantity
                    if line.replaced_quantity == line.quantity:
                        line.is_fully_replaced = True
            if all(rec.damage_replacement_lines.mapped('is_fully_replaced')):
                rec.is_fully_replaced = True
            if all(rec.damage_replacement_lines.mapped('is_fully_returned')):
                rec.is_fully_returned = True

    def _compute_replaced_count(self):
        for rec in self:
            rec.replaced_count = self.env['stock.picking'].sudo().search_count([
                ('damage_replacement_id', '=', rec.id),
                ('damage_replacement_type', '=', 'replace')
            ])

    def _compute_returned_count(self):
        for rec in self:
            rec.returned_count = self.env['stock.picking'].sudo().search_count([
                ('damage_replacement_id', '=', rec.id),
                ('damage_replacement_type', '=', 'return')
            ])

    def action_view_replaced_pickings(self):
        self.ensure_one()
        pickings = self.env['stock.picking'].search([
            ('damage_replacement_id', '=', self.id),
            ('damage_replacement_type', '=', 'replace')
        ])
        return {
            'name': _('Replaced Pickings'),
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'domain': [('id', 'in', pickings.ids)],
            'context': dict(self.env.context, create=False)
        }

    def action_view_returned_pickings(self):
        self.ensure_one()
        pickings = self.env['stock.picking'].search([
            ('damage_replacement_id', '=', self.id),
            ('damage_replacement_type', '=', 'return')
        ])
        return {
            'name': _('Returned Pickings'),
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'stock.picking',
            'domain': [('id', 'in', pickings.ids)],
            'context': dict(self.env.context, create=False)
        }

    @api.onchange('requested_by', 'damage_type')
    def _onchange_sales_center(self):
        for rec in self:
            if rec.requested_by or rec.damage_type:
                if rec.damage_type in ('damage_replacement_asc', 'damage_replacement_aisp'):
                    rec.asc_id = self.env['misl.area.sales.center'].sudo().search(
                        [('asm_id.user_id', '=', rec.requested_by.id)], limit=1)
                else:
                    rec.asc_id = False
                # if not rec.asc_id:
                #     raise ValidationError('You are not assigned to any Area Sales Center.')

    def _create_picking(self, from_location_id=None, to_location_id=None, type_id=None, action_type='return'):

        picking = self.env['stock.picking'].sudo().create({
            'origin': self.name,
            'location_id': from_location_id,
            'location_dest_id': to_location_id,
            'picking_type_id': type_id,
            'state': 'draft',
            'damage_replacement_type': action_type,
            'damage_replacement_id': self.id
        })

        for line in self.damage_replacement_lines.filtered(lambda x: x.quantity > 0):
            self.env['stock.move'].create({
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_qty': line.quantity - line.returned_quantity if action_type == 'return' else line.quantity - line.replaced_quantity,
                'product_uom': line.product_uom.id,
                'location_id': from_location_id,
                'location_dest_id': to_location_id,
                'picking_id': picking.id,
                'damage_replacement_line_id': line.id,
                'damage_replacement_type': action_type
            })
        self.stock_picking_id = picking.id
        return picking

    def move_to_damage_stock(self):
        for rec in self:
            if not rec.bull_station_id:
                raise ValidationError('You need to assign Bull Station.')
            if rec.damage_type in (
                    'damage_replacement_supply_chain', 'damage_replacement_delivery_agent', 'damage_replacement_aisp'):
                from_location_id = rec.bull_station_id.warehouse_id.lot_stock_id if rec.damage_type in (
                    'damage_replacement_supply_chain', 'damage_replacement_aisp') else rec.delivery_agent_location_id
                to_location_id = rec.bull_station_id.warehouse_id.qc_location_id
                type_id = rec.bull_station_id.warehouse_id.int_type_id.id
                return rec._create_picking(from_location_id=from_location_id.id, to_location_id=to_location_id.id,
                                           type_id=type_id)

    def action_replace(self):
        for rec in self:
            if rec.damage_type in ('damage_replacement_aisp', 'damage_replacement_asc'):
                if not rec.asc_id:
                    raise ValidationError('You need to assign Area Sales Center(ASC).')
                return {
                    'type': 'ir.actions.act_window',
                    'name': _('Set Bull Station for Replacement'),
                    'res_model': 'bull.station.return.wizard',
                    'view_mode': 'form',
                    'target': 'new',
                    'context': {'default_damage_replacement_request_id': rec.id, 'default_action_type': 'replace'}
                }

    def action_return(self):
        for rec in self:
            if rec.damage_type in ('damage_replacement_aisp', 'damage_replacement_asc'):
                if not rec.asc_id:
                    raise ValidationError('You need to assign Area Sales Center(ASC).')
                return {
                    'type': 'ir.actions.act_window',
                    'name': _('Select Location for Return'),
                    'res_model': 'bull.station.return.wizard',
                    'view_mode': 'form',
                    'target': 'new',
                    'context': {'default_damage_replacement_request_id': rec.id, 'default_action_type': 'return'}
                }

    def action_cancel(self):
        self.state = 'cancel'

    @api.depends('damage_replacement_lines.quantity')
    def _compute_quantity(self):
        for rec in self:
            rec.quantity = sum(rec.damage_replacement_lines.mapped('quantity'))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            if self.env.context.get('default_damage_type') == 'damage_replacement_asc':
                vals['name'] = self.env['ir.sequence'].next_by_code('damage.replacement.request.asc') or 'New'
            elif self.env.context.get('default_damage_type') == 'damage_replacement_aisp':
                vals['name'] = self.env['ir.sequence'].next_by_code('damage.replacement.request.aisp') or 'New'
            elif self.env.context.get('default_damage_type') == 'damage_replacement_supply_chain':
                vals['name'] = self.env['ir.sequence'].next_by_code('damage.replacement.request.sc') or 'New'
            elif self.env.context.get('default_damage_type') == 'damage_replacement_delivery_agent':
                vals['name'] = self.env['ir.sequence'].next_by_code('damage.replacement.request.da') or 'New'
        return super(DamageReplacement, self).create(vals)

    def action_approve_stage(self):
        if not self.damage_replacement_lines or 0 in self.damage_replacement_lines.mapped('quantity'):
            raise UserError("Please add replacement lines.")
        if self.damage_type in ('damage_replacement_asc', 'damage_replacement_aisp') and not self.asc_id:
            raise UserError("Please select Area Sales Center(ASC).")
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', self.damage_type),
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
            if not self.damage_replacement_lines:
                raise UserError("Please add replacement lines.")
            self._log_approval_history(current_stage, next_stage)
            self.write({
                'is_approved': True,
                'state': 'approved'
            })

    def action_send_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'requisition.send.back.wizard',
            'view_id': self.env.ref('sales_requisition.send_back_wizard_form_requisition').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'damage_replacement_request'),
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

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['damage.replacement.request.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'damage_req_id': self.id,
            'notes': notes
        })


class DamageReplacementLine(models.Model):
    _name = 'damage.replacement.request.line'
    _description = 'Damage Replacement Line'

    _sql_constraints = [
        ('unique_product_damage', 'unique(damage_replacement_id, product_id)',
         'A product can only be in damage replacement for once at a time!'),
    ]

    damage_replacement_id = fields.Many2one('damage.replacement.request', string='Damage Replacement')
    is_approved = fields.Boolean(related='damage_replacement_id.is_approved', stored=True)
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Quantity', digits=(16, 0), default=1.0)
    product_uom = fields.Many2one('uom.uom', related='product_id.uom_id', string='UoM')
    is_fully_replaced = fields.Boolean(string='Is Fully Replaced', default=False)
    is_fully_returned = fields.Boolean(string='Is Fully Returned', default=False)
    returned_quantity = fields.Float(string='Returned Quantity', digits=(16, 0), default=0.0, readonly=True)
    replaced_quantity = fields.Float(string='Replaced Quantity', digits=(16, 0), default=0.0, readonly=True)
    specification = fields.Char(string="Specification",
                                related="product_id.product_specification")
