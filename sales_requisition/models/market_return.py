from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

import logging

_logger = logging.getLogger(__name__)


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    market_return_id = fields.Many2one('market.return', string='Market Return')


class StockMove(models.Model):
    _inherit = 'stock.move'

    market_return_line_id = fields.Many2one('market.return.line', string='Market Return Management')


class MarketReturn(models.Model):
    _name = 'market.return'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Market Return'

    name = fields.Char(string='Name', required=True, readonly=True, default='New')

    market_return_lines = fields.One2many('market.return.line', 'market_return_id',
                                          string='Market Return Lines')
    requested_by = fields.Many2one('res.users', string='Requested By', default=lambda self: self.env.user)
    distribution_id = fields.Many2one('transfer.distribution', string='Delivery',
                                      domain=lambda self: self._get_distribution_domain())
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)')
    asc_code = fields.Char('ASC Code', related='asc_id.code')
    quantity = fields.Float(string='Quantity', digits=(16, 0), compute='_compute_quantity', store=True)
    return_type = fields.Selection([('low_storage', 'Low Storage'), ('improper_packaging', 'Improper Packaging')],
                                   string='Return Type')
    date = fields.Datetime(default=fields.Datetime.now())
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    from_location_id = fields.Many2one('stock.location', string='From Location',
                                       related='bull_station_id.warehouse_id.wh_da_loc_id', readonly=True)
    to_location_id = fields.Many2one('stock.location', string='To Location',
                                     related='bull_station_id.warehouse_id.lot_stock_id', readonly=True)
    reason = fields.Text(string='Reason')
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved'),
                              ('canceled', 'Canceled')],
                             string='State', readonly=True, default='draft', tracking=True)

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'market_return')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'market_return')
        ], order='sequence', limit=1).id,
                                        help="Current approval stage.")
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the approval process is fully approved.")
    approval_history_line_ids = fields.One2many('market.return.request.approval.history', 'return_id',
                                                string="Approval History")
    stock_picking_id = fields.Many2one('stock.picking', string='Stock Picking', readonly=True)
    has_cancel_permission = fields.Boolean(string='Has Cancel Permission',
                                           default=lambda self: self.env.user.has_group('base.group_erp_manager'),
                                           compute='_compute_has_edit_permission')
    def _compute_has_edit_permission(self):
        for rec in self:
            if rec.env.user.has_group('base.group_erp_manager'):
                rec.has_cancel_permission = True
            else:
                if rec.state in ('approved', 'canceled'):
                    rec.has_cancel_permission = False
                else:
                    rec.has_cancel_permission = True
    def _get_distribution_domain(self):
        """
        Return a domain for permitted distributions based on the current user.
        """
        # Find ASCs where the current user is the ASM
        permitted_dists = self.env['transfer.distribution'].search(
            ['|','|',('asc_id.asm_id.user_id.id', '=', self.env.user.id),('asc_id.rsm_id.user_id.id', '=', self.env.user.id),('asc_id.zsm_id.user_id.id', '=', self.env.user.id)])
        # Return domain that filters distributions related to those ASCs
        return [('id', 'in', permitted_dists.ids)]

    def action_create_picking(self):

        self.ensure_one()
        picking = self.env['stock.picking'].sudo().create({
            'origin': self.name,
            'location_id': self.from_location_id.id,
            'location_dest_id': self.to_location_id.id,
            'picking_type_id': self.bull_station_id.warehouse_id.int_type_id.id,
            'state': 'draft',
            'market_return_id': self.id
        })

        for line in self.market_return_lines.filtered(lambda x: x.quantity > 0):
            self.env['stock.move'].create({
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_qty': line.quantity,
                'product_uom': line.product_uom.id,
                'location_id': self.from_location_id.id,
                'location_dest_id': self.to_location_id.id,
                'picking_id': picking.id,
                'market_return_line_id': line.id,
            })
        self.stock_picking_id = picking.id
        return {
            'name': _('Stock Picking'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'stock.picking',
            'type': 'ir.actions.act_window',
            'res_id': picking.id,
        }

    def action_cancel(self):
        self.state = 'canceled'

    @api.depends('market_return_lines.quantity')
    def _compute_quantity(self):
        for rec in self:
            rec.quantity = sum(rec.market_return_lines.mapped('quantity'))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('market.return') or 'New'
        return super(MarketReturn, self).create(vals)

    def action_approve_stage(self):
        if not self.market_return_lines or 0 in self.market_return_lines.mapped('quantity'):
            raise UserError("Please add replacement lines.")
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'market_return'),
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
            if not self.market_return_lines:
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
            ('config_id.approval_type', '=', 'market_return'),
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
        self.env['market.return.request.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'return_id': self.id,
            'notes': notes
        })


class MarketReturnLine(models.Model):
    _name = 'market.return.line'
    _description = 'Market Return Line'

    _sql_constraints = [
        ('unique_product_market_return', 'unique(market_return_id, product_id)',
         'A product can only be in market return for once at a time!'),
    ]
    market_return_id = fields.Many2one('market.return', string='Market Return')
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Quantity', digits=(16, 0), default=1.0)
    product_uom = fields.Many2one('uom.uom', related='product_id.uom_id', string='UoM')
