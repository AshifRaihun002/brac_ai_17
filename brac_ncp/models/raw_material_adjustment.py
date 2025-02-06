from odoo import api, fields, models, _
from odoo.exceptions import UserError


class RawMaterialAdjustment(models.Model):
    _name = 'raw.material.adjustment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Raw Material Adjustment'
    _order = 'id desc'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    from_date = fields.Date(string="From Date", required=True, tracking=True)
    to_date = fields.Date(string="To Date", required=True, tracking=True)
    is_adjusted = fields.Boolean(string="Is Adjusted", readonly=True, default=False)
    raw_material_adjustment_line_ids = fields.One2many('raw.material.adjustment.line', 'raw_material_adjustment_id',
                                                       string="Raw Material Adjustment Lines")
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'rm_adjustment')]", readonly=True,
                                        help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].search(
                                            [('config_id.approval_type', '=', 'rm_adjustment')],
                                            order="sequence asc", limit=1))
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the process is fully approved.")
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', readonly=True, default='draft', tracking=True)
    approval_history_line_ids = fields.One2many('ncp.approval.history', 'rm_adjustment_id',
                                                string="Approval History")
    accounting_date = fields.Date(string="Accounting Date", tracking=True, default=fields.Date.context_today)

    @api.constrains('from_date', 'to_date')
    def _check_date_range(self):
        if self.from_date > self.to_date:
            raise UserError(_("From Date must be less than or equal to To Date"))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('raw.material.adjustment') or 'New'
        return super(RawMaterialAdjustment, self).create(vals)

    def button_adjustment_raw_material(self):
        inventory_location = self.env['stock.location'].sudo().search(
            [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1)

        if not self.accounting_date:
            raise UserError(_("Please select accounting date!"))

        for line in self.raw_material_adjustment_line_ids:
            adjustment_location = line.adjustment_location_id
            on_hand_qty = line.on_hand_qty
            adjustment_qty = line.quantity

            if on_hand_qty < adjustment_qty:
                source_location = adjustment_location.id
                destination_location = line.location_id.id
                quantity_diff = adjustment_qty - on_hand_qty

            elif on_hand_qty > adjustment_qty:
                source_location = line.location_id.id
                destination_location = adjustment_location.id
                quantity_diff = on_hand_qty - adjustment_qty

            else:
                continue

            move_lines = [(0, 0, {
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_qty': quantity_diff,
                'quantity': quantity_diff,
                'location_id': source_location,
                'location_dest_id': destination_location,
                'raw_material_adjustment_line_id': line.id
            })]

            picking_vals = {
                'move_ids_without_package': move_lines,
                'location_id': source_location,
                'location_dest_id': destination_location,
                'picking_type_id': self.env['stock.picking.type'].sudo().search(
                    [('code', '=', 'internal'), ('warehouse_id', '=', line.location_id.warehouse_id.id)],
                    limit=1).id,
                'origin': self.name,
                'scheduled_date': self.accounting_date,
            }

            picking = self.env['stock.picking'].sudo().create(picking_vals)
            picking.sudo().with_context(force_period_date=self.accounting_date).button_validate()

            # for move in picking.move_ids_without_package:
            #     account_move = self.env['account.move'].sudo().search([('stock_move_id', '=', move.id)], limit=1)
            #     if account_move:
            #         account_move.sudo().write({'date': self.accounting_date})

            self.message_post(
                body=_("Product '%s' quantity adjusted to %s in location '%s'.") % (
                    line.product_id.display_name, adjustment_qty, line.location_id.display_name)
            )

        self.is_adjusted = True

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['ncp.approval.history'].create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'rm_adjustment_id': self.id,
            'notes': notes
        })

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'rm_adjustment'),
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

        # Find the previous stage
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'rm_adjustment'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))

        # Check if the user is allowed to send back to the previous stage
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


class RawMaterialAdjustmentLine(models.Model):
    _name = 'raw.material.adjustment.line'
    _description = 'Raw Material Adjustment Line'

    raw_material_adjustment_id = fields.Many2one('raw.material.adjustment', string="Raw Material Adjustment")
    product_id = fields.Many2one('product.product', string="Product")
    quantity = fields.Float(string="Actual On hand Quantity")
    uom_id = fields.Many2one('uom.uom', related="product_id.uom_id", string="UoM")
    location_id = fields.Many2one('stock.location', string="Location", domain="[('usage', '=', 'internal')]")
    adjustment_location_id = fields.Many2one('stock.location', string="Adjustment Location",
                                             domain="[('usage', '=', 'inventory')]")
    user_id = fields.Many2one('res.users', string="User", default=lambda self: self.env.user)
    on_hand_qty = fields.Float(string="On Hand Quantity", compute="_compute_on_hand_qty", store=True)

    @api.depends('location_id', 'product_id')
    def _compute_on_hand_qty(self):
        for line in self:
            line.on_hand_qty = self.env['stock.quant'].sudo()._get_available_quantity(line.product_id,
                                                                                      line.location_id) if line.product_id else 0
