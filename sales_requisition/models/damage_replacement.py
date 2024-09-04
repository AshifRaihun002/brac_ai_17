from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

import logging

_logger = logging.getLogger(__name__)


class DamageReplacement(models.Model):
    _name = 'damage.replacement'
    _description = 'Damage Replacement'

    name = fields.Char(string='Name', required=True, readonly=True)

    damage_replacement_lines = fields.One2many('damage.replacement.line', 'damage_replacement_id',
                                               string='Damage Replacement Lines')
    distribution_id = fields.Many2one('transfer.distribution', string='Delivery')
    quantity = fields.Float(compute='_compute_quantity', store=True)
    damage_type = fields.Selection(
        [('supply_chain', 'Supply Chain'), ('delivery_agent', 'Delivery Agent'), ('asc', 'Area Sales Center'),
         ('aisp', 'AISP')], string='Damage Type')
    responsible_person_id = fields.Many2one('res.partner', string='Responsible Person')
    date = fields.Datetime(default=fields.Datetime.now())
    from_location_id = fields.Many2one('stock.location', string='From Location',
                                       related='distribution_id.source_location')
    to_location_id = fields.Many2one('stock.location', string='To Location',
                                     related='distribution_id.destination_location')
    note = fields.Text(string='Note')
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', related='distribution_id.asc_id',
                             readonly=True)

    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved'),
                              ('canceled', 'Canceled')],
                             string='State', readonly=True, default='draft', tracking=True)

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'damage_replacement')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'damage_replacement')
        ], order='sequence', limit=1).id,
                                        help="Current approval stage.")

    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the approval process is fully approved.")
    approval_history_line_ids = fields.One2many('damage.replacement.approval.history', 'damage_id',
                                                string="Approval History")

    def action_cancel(self):
        self.state = 'canceled'

    @api.depends('damage_replacement_lines.quantity')
    def _compute_quantity(self):
        for rec in self:
            rec.quantity = sum(rec.damage_replacement_lines.mapped('quantity'))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('damage.replacement') or 'New'
        return super(DamageReplacement, self).create(vals)

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'damage_replacement'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)
        if next_stage and self.env.user in next_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in next_stage.user_ids:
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
            ('config_id.approval_type', '=', 'damage_replacement'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)
        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))
        if previous_stage and self.env.user in previous_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'approval_pending'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['damage.replacement.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'damage_id': self.id,
            'notes': notes
        })


class DamageReplacementLine(models.Model):
    _name = 'damage.replacement.line'
    _description = 'Damage Replacement Line'

    damage_replacement_id = fields.Many2one('damage.replacement', string='Damage Replacement')
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Quantity')
    product_uom = fields.Many2one('uom.uom', related='product_id.uom_id', string='UoM')
