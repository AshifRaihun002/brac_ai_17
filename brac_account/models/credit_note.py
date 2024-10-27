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
    total_cost = fields.Float(string='Total Amount', compute='_compute_total_cost')
    from_analytic_account_id = fields.Many2one('account.analytic.account', string='From Cost Center')
    to_analytic_account_id = fields.Many2one('account.analytic.account', string='To Cost Center')
    state = fields.Selection([('draft', 'Draft'),
                              ('confirmed', 'Confirmed'),
                              ('sent', 'Sent'),
                              ('received', 'Received'),
                              ('cancel', 'Cancelled')], string='State', default='draft')

    journal_id = fields.Many2one('account.journal', string='Journal')
    is_send = fields.Boolean(default=True)
    is_receive = fields.Boolean(default=False)
    debit_note_id = fields.Many2one('debit.note', string='Debit Note')
    from_ho_account_id = fields.Many2one('account.account', string='From C/A')
    to_ho_account_id = fields.Many2one('account.account', string='To C/A')
    move_id = fields.Many2one('account.move', string='Journal Entry')

    def receive_credit_note(self):
        for rec in self:
            if rec.state == 'confirmed' and rec.is_receive:
                lines = []
                for line in rec.line_ids:
                    lines += [(0, 0, {
                        'name': rec.name,
                        'account_id': line.account_id.id,
                        'journal_id': rec.journal_id.id,
                        'date': rec.date,
                        'debit': line.cost,
                        'credit': 0,
                        'analytic_distribution': {rec.to_analytic_account_id.id: 100}
                    })]

                debit = {
                    'name': rec.name,
                    'account_id': rec.to_ho_account_id.id,
                    'date': fields.Datetime.now(),
                    'debit': 0,
                    'credit': rec.total_cost,
                    'analytic_distribution': {rec.to_analytic_account_id.id: 100}
                }

                lines += [(0, 0, debit)]

                move = self.env['account.move'].create({
                    'narration': rec.name,
                    'ref': rec.name,
                    'journal_id': rec.journal_id.id,
                    'date': fields.Date.context_today(self),
                    'line_ids': lines
                })
                move.action_post()

                rec.move_id = move.id

                debit_note = rec.debit_note_id
                debit_note.state = 'received'
                debit_note.move_id.action_post()
                rec.state = 'received'

    def confirm(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'confirmed'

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

    product_id = fields.Many2one('product.product', string="Product", required=False)
    account_id = fields.Many2one('account.account', string='Account')
    cost = fields.Float(string="Amount", required=True)
    remarks = fields.Text(string="Remarks")
    credit_note_id = fields.Many2one('credit.note', string="Credit Note")
