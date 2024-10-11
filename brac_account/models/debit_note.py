from odoo import models, fields, api, _


class DebitNote(models.Model):
    _name = 'debit.note'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Debit Note'

    name = fields.Char(string="Reference", required=True, copy=False, readonly=True, default='New')
    note_type = fields.Selection([('inter_company', 'Inter-Company'), ('inter_cost_center', 'Inter-Cost-Center')],
                                 string="Type", required=True, default='inter_company')
    date = fields.Date(string="Date")
    line_ids = fields.One2many('debit.note.line', 'debit_note_id', string="Debit Lines")
    total_cost = fields.Float(string='Total Cost', compute='_compute_total_cost')
    from_analytic_account_id = fields.Many2one('account.analytic.account', string='From Account')
    to_analytic_account_id = fields.Many2one('account.analytic.account', string='To Account')

    @api.depends('line_ids.cost')
    def _compute_total_cost(self):
        for rec in self:
            rec.total_cost = sum(rec.line_ids.mapped('cost'))

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('debit.note') or _('New')
        return super(DebitNote, self).create(vals)


class DebitNoteLine(models.Model):
    _name = 'debit.note.line'
    _description = 'Debit Note Line'

    product_id = fields.Many2one('product.product', string="Product", required=True)
    cost = fields.Float(string="Cost", required=True)
    debit_note_id = fields.Many2one('debit.note', string="Debit Note")
