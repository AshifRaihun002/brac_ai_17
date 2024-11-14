from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.fields import Command


class AnimalCulling(models.Model):
    _name = 'animal.culling'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Animal Culling'
    _order = 'name desc'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True, help="The Animal you want to Cull")
    animal_name = fields.Char(related="animal_id.animal_name", string="Name", store=True)
    culling_type = fields.Selection([('death', 'Death'), ('sale', 'Sale'), ('disposal', 'Disposal')],
                                    string="Culling Type", required=True, help="Culling Type of the Animal")
    approval_type = fields.Selection([('pre_factor', 'Pre Factor'), ('post_factor', 'Post Factor')],
                                     string="Approval Type", required=True, tracking=True,
                                     help="Is the culling is made before the approval or after the approval")
    disposal_method_id = fields.Many2one('disposal.method', string="Disposal Method",
                                         help="Disposal Method of the Animal")
    disposal_date = fields.Date(string="Disposal Date", help="Disposal Date of the Animal")
    disinfectant = fields.Char(string="Disinfectant", help="Disinfectant of the Animal")
    disposed_employee_id = fields.Many2one('hr.employee', string='Disposed By',
                                           help="The person who disposed the animal")
    checked_employee_id = fields.Many2one('hr.employee', string='Checked By', help="The person checked the disposal")
    disposal_reason = fields.Text(string="Disposal Reason")
    death_date = fields.Date(string="Death Date", help="Death Date of the Animal")
    death_reason = fields.Text(string="Death Reason")
    attachment = fields.Binary(string="Attachment")
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'culling')]", readonly=True,
                                        help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].search(
                                            [('config_id.approval_type', '=', 'culling')],
                                            order="sequence asc", limit=1))
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the culling process is fully approved.")
    sale_order_id = fields.Many2one('sale.order', string="Sale Order", help="Sale Order of the Animal")
    # stock_move_id = fields.Many2one('stock.move', string="Stock Move", help="Stock Move of the Animal")
    partner_id = fields.Many2one('res.partner', string="Customer", tracking=True, help="Customer of the Animal")
    order_count = fields.Integer(string="Order Count", compute='_compute_order_count')
    # move_count = fields.Integer(string="Move Count", compute='_compute_stock_move_count')
    picking_count = fields.Integer(string='Picking Count', compute='_compute_stock_picking_count')
    stock_picking_id = fields.Many2one('stock.picking', string='Stock Picking', help='Picking of the Culling Process')
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', readonly=True, default='draft', tracking=True)
    approval_history_line_ids = fields.One2many('animal.approval.history', 'culling_id', string="Approval History")
    book_value = fields.Float(string="Book Value", compute='_compute_book_value', store=True)
    sale_reason = fields.Text(string="Sale Reason")

    @api.depends('animal_id')
    def _compute_book_value(self):
        for record in self:
            if record.animal_id and record.animal_id.purchase_order_id:
                record.book_value = record.animal_id.purchase_order_id.amount_total
            else:
                record.book_value = 0


    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['animal.approval.history'].create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'culling_id': self.id,
            'notes': notes
        })

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'culling'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)

        # if next_stage.is_final():
        #     self.approval_stage_id = next_stage.id
        #     self.write({
        #         'is_approved': True,
        #         'state': 'approved'
        #     })
        if next_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in current_stage.user_ids:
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
            ('config_id.approval_type', '=', 'culling'),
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
            'res_model': 'approval.sent.back.wizard',
            'view_id': self.env.ref('brac_animal_profile.sent_back_wizard_form').id,
            'target': 'new',
        }

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('animal.culling') or 'New'
        result = super(AnimalCulling, self).create(vals)
        return result

    def button_sale_order(self):
        if not self.is_approved:
            raise UserError("The culling process must be approved before creating a sale order.")

        if self.culling_type != 'sale':
            raise UserError("Culling type must be 'Sale' to create a sale order.")

        if not self.partner_id:
            raise UserError("Please select a customer for the sale order.")

        # sale_order = self.sudo().env['sale.order'].create({
        #     'partner_id': self.partner_id.id,  # Replace with appropriate customer
        #     'order_line': [(0, 0, {
        #         'name': self.animal_id.product_id.display_name,
        #         'product_id': self.animal_id.product_id.id,
        #         'product_uom': self.animal_id.product_id.uom_id.id,
        #         'product_uom_qty': 1,
        #     })],
        # })
        # self.write({'sale_order_id': sale_order.id})
        # self.animal_id.write({'state': 'culling'})

        return {
            'type': 'ir.actions.act_window',
            'name': _('Sale Order'),
            'res_model': 'sale.order',
            'view_mode': 'form',
            'view_type': 'form',
            'target': 'current',
            'context': {
                'default_culling_id': self.id,  # Link to the culling record
                'default_company_id': self.env.company.id,  # Set default company
                'default_warehouse_id': self.animal_id.bull_station_id.warehouse_id.id,
                'default_order_line': [(0, 0, {
                    'product_id': self.animal_id.product_id.id,  # Product ID
                    'product_uom_qty': 1,  # Default quantity (can be adjusted)
                    'product_uom': self.animal_id.product_id.uom_id.id,  # UOM ID
                })],
            }
        }

    def button_death_dispose(self):
        if not self.is_approved:
            raise UserError("The culling process must be approved before disposing / death.")

        if self.culling_type not in ['death', 'disposal']:
            raise UserError("Culling type must be 'Death' or 'Disposal' to dispose / death.")

        if not self.animal_id.bull_station_id:
            raise UserError("Please select a Bull Station for the animal.")

        move_line_ids = [(0, 0, {
            'product_id': self.animal_id.product_id.id,
            'product_uom_id': self.animal_id.product_id.uom_id.id,
            'location_id': self.animal_id.bull_station_id.warehouse_id.lot_stock_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search(
                [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1).id,
            'quantity': 1,
            'lot_id': self.animal_id.lot_id.id,
        })]

        picking_vals = {
            'move_line_ids': move_line_ids,
            'location_id': self.animal_id.bull_station_id.warehouse_id.lot_stock_id.id,
            'location_dest_id': self.env['stock.location'].sudo().search(
                [('usage', '=', 'inventory'), ('scrap_location', '=', False)], limit=1).id,
            'picking_type_id': self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'internal'), ('warehouse_id', '=', self.animal_id.bull_station_id.warehouse_id.id)],
                limit=1).id,
            'origin': self.name,
            'scheduled_date': fields.Date.context_today(self),
        }

        picking = self.env['stock.picking'].sudo().create(picking_vals)
        picking.sudo().button_validate()

        self.animal_id.write({'state': 'culling'})
        self.stock_picking_id = picking.id

    def _compute_order_count(self):
        for rec in self:
            rec.order_count = len(self.env['sale.order'].sudo().search([('culling_id', '=', rec.id)]))

    @api.depends('stock_picking_id')
    def _compute_stock_picking_count(self):
        for rec in self:
            rec.picking_count = len(rec.stock_picking_id)

    def action_open_sale_order(self):
        self.ensure_one()
        order = self.sale_order_id
        return {
            'name': _('Sale Order'),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': order.id,
            'view_mode': 'form',
        }

    def action_open_stock_picking(self):
        self.ensure_one()
        picking = self.stock_picking_id
        return {
            'name': _('Stock Picking'),
            'type': 'ir.actions.act_window',
            'res_model': 'stock.picking',
            'res_id': picking.id,
            'view_mode': 'form',
        }


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    culling_id = fields.Many2one('animal.culling', string='Culling ID')
