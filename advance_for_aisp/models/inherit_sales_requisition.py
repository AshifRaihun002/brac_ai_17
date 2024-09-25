from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SalesRequisition(models.Model):
    _inherit = 'sales.requisition'
    _description = 'Sales Requisition'

    # Existing fields...

    advance_id = fields.Many2one('brac.advance.management', string="Generated Advance", readonly=True)
    received_amount = fields.Float('Received Amount', related='advance_id.advance_received', readonly=True)

    def action_generate_advance(self):
        self.ensure_one()

        if self.state in ('approved', 'canceled'):
            raise UserError(_("You can cannot generate an advance from an approved or cancelled requisition."))
        if self.advance_id:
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
