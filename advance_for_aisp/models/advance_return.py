from odoo import models, fields, api, _
from odoo.exceptions import ValidationError,UserError


class AdvanceReturn(models.Model):
    _name = 'advance.return'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']

    name = fields.Char(string='Advance', default='New', readonly=True, required=True)
    aisp_id = fields.Many2one('res.partner', string='AISP', domain=[('is_aisp', '=', True)], required=True)
    advance_id = fields.Many2one('brac.advance.management', string='Advance', domain="""[('aisp_id', '=', aisp_id)]""",
                                 required=True)
    aisp_brac_id = fields.Char(string="AISP ID", related='aisp_id.aisp_id')
    asc_id = fields.Many2one('misl.area.sales.center', string='ASC', related='aisp_id.asc_id')
    region_id = fields.Many2one('misl.region', string='Region', related='aisp_id.region_id')
    zone_id = fields.Many2one('misl.zone', string='Zone', related='aisp_id.zone_id')
    advance_amount = fields.Float(string='Advance Amount', related='advance_id.advance_received',
                                  domain="""[('aisp_id', '=', aisp_id)]""")
    adjusted_amount = fields.Float(string='Adjusted Amount', related='advance_id.adjusted_amount')
    remaining_amount = fields.Float(string='Remaining Balance', related='advance_id.remaining_amount')
    return_amount = fields.Float(string='Return Amount', required=True, tracking=True)
    move_id = fields.Many2one('account.move', string='Journal Entry', ondelete='restrict', readonly=True)
    return_date = fields.Datetime(string='Return date', default=fields.Datetime.now, required=True, tracking=True)
    state = fields.Selection([('draft', 'Draft'),
                              ('confirmed', 'Confirmed'), ], string='Status', readonly=True, default='draft')

    @api.constrains('return_amount')
    def _check_return_amount(self):
        for ar in self:
            if ar.return_amount > ar.advance_amount:
                raise ValidationError(_('Advance amount cannot be greater than Advance amount'))
            if ar.return_amount > ar.remaining_amount:
                raise ValidationError(_('Advance amount cannot be greater than remaining advance amount'))
            if ar.return_amount <= 0.0:
                raise ValidationError(_('Advance amount cannot be 0 or Negative amount'))

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('advance.return') or 'New'
        return super(AdvanceReturn, self).create(vals)

    @api.onchange('aisp_id')
    def _onchange_(self):
        for record in self:
            if record.aisp_id:
                record.advance_id = None

    def confirm(self):
        for record in self:
            if record.state == 'draft':
                if record.return_amount > record.remaining_amount:
                    raise ValidationError(_('Return amount cannot be greater than remaining advance amount'))
                record.post_journal_entry()
                record.state = 'confirmed'

    def view_journal_entry(self):
        return {
            'name': 'Journal Entry',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('advance_return_id', '=', self.id)],
            'context': {'create': False, 'edit': False},
        }

    def post_journal_entry(self):
        payable_account = self.env['ir.config_parameter'].sudo().get_param(
            'advance_for_aisp.advance_payable_account')
        if not payable_account:
            raise UserError(_('Please Provide Advance account in setting'))
        for ar in self:
            company = self.env.company
            line_debit = {
                'name': _('Advance Payable'),
                'debit': ar.return_amount,
                'credit': 0.0,
                'account_id': int(payable_account),  # bank account
                'partner_id': ar.aisp_id.id,
                'is_advance_return_line': True
            }
            line_credit = {
                'name': _('Advance Return'),
                'debit': 0.0,
                'credit': ar.return_amount,
                'account_id': ar.advance_id.journal_id.default_account_id.id,  # AISP payable account
                'partner_id': ar.aisp_id.id,
                'is_advance_return_line': True
            }
            vals = {
                'journal_id': ar.advance_id.journal_id.id,
                'line_ids': [(0, 0, line_debit), (0, 0, line_credit)],
                'narration': _(f'Advance Return for AISP: {ar.name}'),
                'ref': ar.name,
                'date': ar.return_date,
                'company_id': company.id,
                'advance_return_id': ar.id,
                'move_type': 'entry'
            }
            acc = self.env['account.move'].sudo().create(vals)
            acc.action_post()
            ar.write({'move_id': acc.id})

    @api.constrains('return_amount', 'advance_amount')
    def _check_return_amount(self):
        for ar in self:
            if ar.return_amount > ar.advance_amount:
                raise ValidationError(_('Advance amount cannot be greater than Advance amount'))
            if ar.return_amount < 0.0:
                raise ValidationError(_('Advance amount cannot be Negative amount'))
