from odoo import api, fields, models, _
from odoo.exceptions import UserError


class SemenAdjustment(models.Model):
    _name = "semen.adjustment"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Semen Adjustment"

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    from_date = fields.Date(string="From Date", required=True, tracking=True)
    to_date = fields.Date(string="To Date", required=True, tracking=True)
    is_adjusted = fields.Boolean(string="Is Adjusted", readonly=True, default=False)
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'semen_adjustment')]", readonly=True,
                                        help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].search(
                                            [('config_id.approval_type', '=', 'semen_adjustment')],
                                            order="sequence asc", limit=1))
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the process is fully approved.")
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', readonly=True, default='draft', tracking=True)
    semen_adjustment_line_ids = fields.One2many('semen.adjustment.line', 'semen_adjustment_id',
                                                string="Semen Adjustment Lines")
    approval_history_line_ids = fields.One2many('ncp.approval.history', 'semen_adjustment_id',
                                                string="Approval History")
    accounting_date = fields.Date(string="Accounting Date", tracking=True, default=fields.Date.context_today)

    @api.constrains('from_date', 'to_date')
    def _check_date_range(self):
        for rec in self:
            if rec.from_date > rec.to_date:
                raise UserError(_("To Date must be greater than From Date"))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('semen.adjustment') or 'New'
        return super(SemenAdjustment, self).create(vals)

    def button_adjustment_semen(self):
        # adjustment_location = self.env['stock.location'].sudo().search(
        #     [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1)
        if not self.accounting_date:
            raise UserError(_("Please select accounting date!"))

        for line in self.semen_adjustment_line_ids:
            product_qty = self.env['stock.quant'].sudo().search(
                [('product_id', '=', line.product_id.id), ('location_id', '=', line.location_id.id),
                 ('lot_id', '=', line.lot_id.id)]).quantity

            warehouse = line.location_id.warehouse_id
            adjustment_location = line.adjustment_location_id
            previous_qty = product_qty
            new_qty = line.quantity

            if new_qty > product_qty:
                source_location  = adjustment_location.id
                destination_location = line.location_id.id
                quantity_diff = new_qty - product_qty

            elif new_qty < product_qty:
                source_location = line.location_id.id
                destination_location = adjustment_location.id
                quantity_diff = product_qty - new_qty

            else:
                continue

            move_line_ids = [(0, 0, {
                'product_id': line.product_id.id,
                'location_id': source_location,
                'location_dest_id': destination_location,
                'quantity': quantity_diff,
                'lot_id': line.lot_id.id,
            })]

            picking_vals = {
                'move_line_ids': move_line_ids,
                'location_id': source_location,
                'location_dest_id': destination_location,
                'picking_type_id': self.env['stock.picking.type'].sudo().search(
                    [('code', '=', 'internal'), ('warehouse_id', '=', warehouse.id)],
                    limit=1).id,
                'origin': self.name,
                'scheduled_date': fields.Date.context_today(self),
            }

            picking = self.env['stock.picking'].sudo().create(picking_vals)
            picking.sudo().button_validate()

            for move in picking.move_ids_without_package:
                account_move = self.env['account.move'].sudo().search([('stock_move_id', '=', move.id)], limit=1)
                if account_move:
                    account_move.sudo().write({'date': self.accounting_date})

            self.message_post(
                body=_("Product '%s' quantity updated from %s to %s in location '%s'.") % (
                    line.product_id.display_name, previous_qty, new_qty, line.location_id.display_name)
            )

        self.is_adjusted = True


    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['ncp.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'semen_adjustment_id': self.id,
            'notes': notes
        })


    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'semen_adjustment'),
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
            ('config_id.approval_type', '=', 'semen_adjustment'),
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


class SemenAdjustmentLine(models.Model):
    _name = "semen.adjustment.line"
    _description = "Semen Adjustment Line"

    semen_adjustment_id = fields.Many2one('semen.adjustment', string="Semen Adjustment")
    location_id = fields.Many2one('stock.location', string="Location", domain="[('usage', '=', 'internal')]",
                                  required=True)
    product_id = fields.Many2one('product.product', string="Product", domain="[('is_eligible_jss', '=', True)]",
                                 required=True)
    uom_id = fields.Many2one('uom.uom', related="product_id.uom_id", string="UoM")
    lot_id = fields.Many2one('stock.lot', string='Lot', domain="[('product_id', '=', product_id)]",
                             help='Lot of the straw you want to select for NCP')
    quantity = fields.Integer(string="Adjusted Quantity", required=True)
    user_id = fields.Many2one('res.users', string="User", default=lambda self: self.env.user)
    on_hand_qty = fields.Float(string="On Hand Quantity", compute="_compute_on_hand_qty", store=True)
    adjustment_location_id = fields.Many2one('stock.location', string="Adjustment Location",
                                             domain="[('usage', '=', 'inventory')]")

    @api.depends('location_id', 'product_id', 'lot_id')
    def _compute_on_hand_qty(self):
        for line in self:
            product_qty = self.env['stock.quant'].sudo().search(
                [('product_id', '=', line.product_id.id), ('location_id', '=', line.location_id.id), ('lot_id', '=', line.lot_id.id)]).quantity
            line.on_hand_qty = product_qty

    # @api.constrains('quantity')
    # def _check_quantity(self):
    #     for line in self:
    #         if line.quantity <= 0:
    #             raise UserError(_("Quantity must be greater than 0"))
