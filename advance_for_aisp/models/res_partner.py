from odoo import models, fields, api


class Partner(models.Model):
    _inherit = 'res.partner'

    advance_remaining = fields.Float(compute='_compute_advance_remaining', store=True)
    advance_ids = fields.One2many('brac.advance.management', 'aisp_id', string="Generated Advances")

    @api.depends('advance_ids')
    def _compute_advance_remaining(self):
        for partner in self:
            partner.advance_remaining = sum(advance.remaining_amount for advance in
                                            self.env['brac.advance.management'].search(
                                                [('aisp_id', '=', partner.id), ('state', '=', 'approved')]))

    def view_advance(self):
        return {
            'name': 'Invoices',
            'type': 'ir.actions.act_window',
            'res_model': 'brac.advance.management',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.env['brac.advance.management'].search([('aisp_id', '=', self.id)]).ids)],
            'context': {'create': False, 'edit': False},
        }
