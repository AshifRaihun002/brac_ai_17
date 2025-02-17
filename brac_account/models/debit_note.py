from odoo import models, fields, api, _
from odoo.exceptions import UserError


class DebitNote(models.Model):
    _name = 'debit.note'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Debit Note'
    _order = 'id desc'

    name = fields.Char(string="Reference", required=True, copy=False, readonly=True, default='New')
    note_type = fields.Selection([('inter_company', 'Inter-Company'), ('inter_cost_center', 'Inter-Cost-Center')],
                                 string="Type", required=True, default='inter_company')
    date = fields.Date(string="Sending Date")
    received_date = fields.Date(string="Received Date")
    line_ids = fields.One2many('debit.note.line', 'debit_note_id', string="Debit Lines")
    total_cost = fields.Float(string='Total Amount', compute='_compute_total_cost')
    from_analytic_account_id = fields.Many2one('account.analytic.account', string='From Cost Center')
    to_analytic_account_id = fields.Many2one('account.analytic.account', string='To Cost Center')
    state = fields.Selection([('draft', 'Draft'),
                              ('confirmed', 'Confirmed'),
                              ('sent', 'Sent'),
                              ('received', 'Received'),
                              ('cancel', 'Cancelled')], string='State', default='draft')

    journal_id = fields.Many2one('account.journal', string='Journal', default=lambda self: self.env['account.journal'].search([('type', '=', 'general')], limit=1))
    is_send = fields.Boolean(default=True)
    credit_note_id = fields.Many2one('credit.note', string='Credit Note')
    from_ho_account_id = fields.Many2one('account.account', string='From C/A')
    to_ho_account_id = fields.Many2one('account.account', string='To C/A')
    move_id = fields.Many2one('account.move', string='Journal Entry')
    is_receive = fields.Boolean(default=False)
    from_warehouse_id = fields.Many2one('stock.warehouse', string='From Warehouse',
                                        compute='_compute_from_warehouse_id', store=True)
    to_warehouse_id = fields.Many2one('stock.warehouse', string='To Warehouse',
                                      compute='_compute_to_warehouse_id', store=True)

    @api.depends('from_analytic_account_id')
    def _compute_from_warehouse_id(self):
        for rec in self:
            warehouse = self.env['stock.warehouse'].sudo().search([('analytic_account_id', '=', rec.from_analytic_account_id.id)],
                                                           limit=1)
            rec.from_warehouse_id = warehouse if warehouse else False

    @api.depends('to_analytic_account_id')
    def _compute_to_warehouse_id(self):
        for rec in self:
            warehouse = self.env['stock.warehouse'].sudo().search([('analytic_account_id', '=', rec.to_analytic_account_id.id)],
                                                           limit=1)
            rec.to_warehouse_id = warehouse if warehouse else False

    def send_debit_note(self):
        for rec in self:
            if rec.from_warehouse_id and rec.from_warehouse_id.id not in self.env.user.allowed_warehouse_ids:
                raise UserError(_("You do not have access to send from this warehouse."))

            if rec.state == 'confirmed' and rec.is_send:
                lines = []
                for line in rec.line_ids:
                    lines += [(0, 0, {
                        'name': rec.name,
                        'account_id': line.account_id.id,
                        'journal_id': rec.journal_id.id,
                        'date': rec.date,
                        'debit': line.cost,
                        'credit': 0,
                        'analytic_distribution': {rec.from_analytic_account_id.id: 100}
                    })]

                debit = {
                    'name': rec.name,
                    'account_id': rec.from_ho_account_id.id,
                    'date': rec.date,
                    'debit': 0,
                    'credit': rec.total_cost,
                    'analytic_distribution': {rec.from_analytic_account_id.id: 100}
                }

                lines += [(0, 0, debit)]

                move = self.env['account.move'].create({
                    'narration': rec.name,
                    'ref': rec.name,
                    'journal_id': rec.journal_id.id,
                    'date': rec.date,
                    'line_ids': lines
                })

                rec.move_id = move.id

                if rec.note_type == 'inter_cost_center':

                    credit_note_vals = {
                        'note_type': rec.note_type,
                        'date': rec.date,
                        'from_analytic_account_id': rec.from_analytic_account_id.id,
                        'to_analytic_account_id': rec.to_analytic_account_id.id,
                        'is_send': False,
                        'is_receive': True,
                        'from_ho_account_id': rec.from_ho_account_id.id,
                        'to_ho_account_id': rec.to_ho_account_id.id,
                        'debit_note_id': rec.id,
                        'line_ids': [(0, 0, {
                            'product_id': line.product_id.id,
                            'account_id': line.account_id.id,
                            'cost': line.cost,
                            'remarks': line.remarks}) for line in rec.line_ids]
                    }

                    credit_note = self.env['credit.note'].create(credit_note_vals)
                    rec.credit_note_id = credit_note.id

                else:
                    move.action_post()
                rec.state = 'sent'

    def receive_debit_note(self):
        for rec in self:
            if rec.to_warehouse_id and rec.to_warehouse_id.id not in self.env.user.allowed_warehouse_ids:
                raise UserError(_("You do not have access to receive at this warehouse."))

            if rec.state == 'confirmed' and rec.is_receive:
                lines = []
                for line in rec.line_ids:
                    lines += [(0, 0, {
                        'name': rec.name,
                        'account_id': line.account_id.id,
                        'journal_id': rec.journal_id.id,
                        'date': rec.received_date,
                        'debit': line.cost,
                        'credit': 0,
                        'analytic_distribution': {rec.to_analytic_account_id.id: 100}
                    })]


                debit = {
                    'name': rec.name,
                    'account_id': rec.to_ho_account_id.id,
                    'date': rec.received_date,
                    'debit': 0,
                    'credit': rec.total_cost,
                    'analytic_distribution': {rec.to_analytic_account_id.id: 100}
                }

                lines += [(0, 0, debit)]

                move = self.env['account.move'].create({
                    'narration': rec.name,
                    'ref': rec.name,
                    'journal_id': rec.journal_id.id,
                    'date': rec.received_date,
                    'line_ids': lines
                })
                move.action_post()

                rec.move_id = move.id

                credit_note = rec.credit_note_id
                credit_note.state = 'received'
                credit_note.move_id.action_post()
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
            vals['name'] = self.env['ir.sequence'].next_by_code('debit.note') or _('New')
        return super(DebitNote, self).create(vals)





class DebitNoteLine(models.Model):
    _name = 'debit.note.line'
    _description = 'Debit Note Line'

    product_id = fields.Many2one('product.product', string="Product", required=False)
    account_id = fields.Many2one('account.account', string='Account')
    cost = fields.Float(string="Amount", required=True)
    remarks = fields.Text(string="Remarks")
    debit_note_id = fields.Many2one('debit.note', string="Debit Note")
