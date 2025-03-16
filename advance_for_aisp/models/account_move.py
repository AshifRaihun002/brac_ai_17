from odoo import models, fields, api, _, Command

from odoo.exceptions import ValidationError


class AccountMove(models.Model):
    _inherit = 'account.move'

    advance_id = fields.Many2one('brac.advance.management', string='Advance Reference', readonly=True)
    advance_ids = fields.Many2many('brac.advance.management', string='Advance References')
    advance_return_id = fields.Many2one('advance.return', string='Advance Return', readonly=True)

    def action_adjustment_wizard(self):
        for rec in self:
            if rec.move_type == 'out_invoice':
                if rec.line_ids[0].sale_line_ids[0].order_id.state != 'sale':
                    raise ValidationError('Ensure Sale order is confirmed')
        return {
            'name': "Advance Adjustment",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'adjustment.wizard',
            'view_id': self.env.ref('advance_for_aisp.advance_adjustment_wizard').id,
            'target': 'new',
            'context': {'default_aisp_id': self.partner_id.id, 'default_amount': self.amount_residual}
        }


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    is_advance_line = fields.Boolean(string='Advance Line', default=False, readonly=True)
    is_advance_return_line = fields.Boolean(string='Advance Return Line', default=False, readonly=True)