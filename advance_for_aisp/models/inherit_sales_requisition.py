from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SalesRequisition(models.Model):
    _inherit = 'sales.requisition'
    _description = 'Sales Requisition'

    # Existing fields...

    advance_ids = fields.One2many('brac.advance.management', 'requisition_id', string="Generated Advance",
                                  readonly=True)
    advanced_amount = fields.Float('Adavnce Amount', compute='_compute_advance_amount',
                                   readonly=True)  # change field name to advance_amount, correct the compute function

    def _compute_advance_amount(self):
        for req in self:
            req.advanced_amount = sum(
                req.advance_ids.filtered(lambda r: r.state != 'cancel').mapped('advance_received'))
            req.remaining_amount = req.total_amount - req.advanced_amount

    def action_generate_advance(self):
        self.ensure_one()
        if self.advanced_amount >= self.total_amount:
            raise UserError(_("Advance amount cannot be greater than or equal to total amount."))
        if self.state in ('canceled'):
            raise UserError(_("You can cannot generate an advance from an approved or cancelled requisition."))
        if self.advance_ids:
            raise UserError(_("Advance has already been generated for this requisition."))

        # Create the advance record
        # advance_vals = {
        #     'aisp_id': self.aisp_id.id,
        #     'asc_id': self.asc_id.id,
        #     'zone': self.zone_id.id,
        #     'region': self.region_id.id,
        #     'advance_received': self.received_amount,  # Assuming received amount is used for advance
        #     'state': 'draft',
        # }
        #
        # advance = self.env['brac.advance.management'].create(advance_vals)

        # Link the generated advance to the requisition
        # self.advance_id = advance.id

        advance_context = {
            'default_aisp_id': self.aisp_id.id,
            'default_asc_id': self.asc_id.id,
            'default_requisition_id': self.id,
            'default_zone': self.zone_id.id,
            'default_region': self.region_id.id,
            'default_advance_received': self.received_amount,
            'default_state': 'draft',
        }
        return {
            'name': _('Advance Management'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'brac.advance.management',
            'type': 'ir.actions.act_window',
            'context': advance_context,
            # 'res_id': advance.id,
        }

    def view_advance(self):
        return {
            'name': 'Advances',
            'type': 'ir.actions.act_window',
            'res_model': 'brac.advance.management',
            'view_mode': 'tree,form',
            'domain': [
                ('id', 'in', self.env['brac.advance.management'].search([('requisition_id', '=', self.id)]).ids)],
            'context': {'create': False, 'edit': False},
        }
