from odoo import models, fields, api, _


class CreditNote(models.Model):
    _name = 'credit.note'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Credit Note'

    name = fields.Char(string="Reference", required=True, copy=False, readonly=True, default='New')
    note_type = fields.Selection([('inter_company', 'Inter-Company'), ('inter_cost_center', 'Inter-Cost-Center')],
                                 string="Type", required=True, default='inter_company')
    date = fields.Date(string="Date")
    line_ids = fields.One2many('credit.note.line', 'credit_note_id', string="Credit Lines")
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
            vals['name'] = self.env['ir.sequence'].next_by_code('credit.note') or _('New')
        return super(CreditNote, self).create(vals)


class CreditNoteLine(models.Model):
    _name = 'credit.note.line'
    _description = 'Credit Note Line'

    product_id = fields.Many2one('product.product', string="Product", required=True)
    cost = fields.Float(string="Cost", required=True)
    credit_note_id = fields.Many2one('credit.note', string="Credit Note")
