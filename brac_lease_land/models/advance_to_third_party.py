from odoo import api, fields, models, _
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta


class AdvanceToThirdParty(models.Model):
    _name = 'advance.third.party'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Advance To Third Party'

    name = fields.Char(string="Ref", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    date = fields.Date(string="Date", help="Date of the Advance", tracking=True)
    total_month = fields.Integer(string="Total Month", help="Total Month of the Advance", tracking=True)
    total_amount = fields.Float(string="Total Amount", required=True, help="Total Amount of the Advance", tracking=True)
    monthly_adjustment = fields.Float(string="Monthly Adjustment", help="Monthly Adjustment of the Advance",
                                      tracking=True, compute="_compute_monthly_adjustment")
    total_adjusted = fields.Float(string="Total Adjusted", help="Total Adjusted Amount of the Advance", tracking=True,
                                  compute="_compute_total_adjusted")
    total_remaining = fields.Float(string="Total Remaining", help="Total Remaining Amount of the Advance",
                                   tracking=True, compute="_compute_total_remaining")
    total_month_adjusted = fields.Integer(string="Total Month Adjusted", help="Total Month Adjusted of the Advance",
                                          tracking=True, compute="_compute_total_month_adjusted")
    total_month_remaining = fields.Integer(string="Total Month Remaining", help="Total Month Remaining of the Advance",
                                           tracking=True, compute="_compute_total_month_remaining")
    adjustment_start_date = fields.Date(string="Adjustment Start Date", help="Adjustment Start Date of the Advance",
                                        tracking=True)
    lease_land_id = fields.Many2one('lease.land', string="Lease Land", tracking=True)
    payment_schedule_id = fields.Many2one('payment.schedule.line', string='Payment Schedule Reference', tracking=True)
    adjustment_line_ids = fields.One2many('adjustment.line', 'advance_id', string="Adjustment Lines")

    journal_id = fields.Many2one('account.journal', string="Journal", help="Journal for Payment",
                                 domain=[('type', 'in', ('bank', 'cash'))])
    debit_account_id = fields.Many2one('account.account', string="Debit Account")
    expense_account_id = fields.Many2one('account.account', string="Expense Account")
    account_move_ids = fields.One2many('account.move', 'advance_to_third_party_id', string="Payments")
    payment_count = fields.Integer(string="Payment Count", compute='_compute_payment_count')
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirmed'), ('approved', 'Approved'),
                               ('paid', 'Paid')], default='draft', string="Status", tracking=True)

    def button_confirm(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'confirm'

    def button_approve(self):
        for rec in self:
            if rec.state == 'confirm':
                rec.state = 'approved'

    @api.depends('account_move_ids')
    def _compute_payment_count(self):
        for record in self:
            record.payment_count = len(record.account_move_ids)

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("advance.third.party")
        values['name'] = sequence
        return super(AdvanceToThirdParty, self).create(values)

    def button_generate_adjustment_schedule(self):
        self.ensure_one()
        self.adjustment_line_ids.unlink()

        if not self.total_month:
            raise UserError(_("Please enter total month!"))

        if not self.monthly_adjustment:
            raise UserError(_("Please enter monthly adjustment!"))

        if not self.adjustment_start_date:
            raise UserError(_("Please enter adjustment start date!"))

        adjustment_date = self.adjustment_start_date

        for i in range(self.total_month):
            sequence = self.name + '/' + 'AS-%04d' % (i + 1)
            self.adjustment_line_ids.sudo().create({
                'name': sequence,
                'advance_id': self.id,
                'date': adjustment_date,
                'amount': self.monthly_adjustment,
                'status': 'due'
            })

            adjustment_date = adjustment_date + relativedelta(months=1)

        self.message_post(body=_(f"Adjustment Schedule generated successfully by {self.env.user.name}"))

    @api.depends('total_amount', 'total_month')
    def _compute_monthly_adjustment(self):
        for record in self:
            if record.total_month:
                record.monthly_adjustment = record.total_amount / record.total_month
            else:
                record.monthly_adjustment = 0

    @api.depends('adjustment_line_ids.amount', 'adjustment_line_ids.status')
    def _compute_total_adjusted(self):
        for record in self:
            total_adjusted = sum(line.amount for line in record.adjustment_line_ids if line.status == 'adjusted')
            record.total_adjusted = total_adjusted

    @api.depends('total_amount', 'total_adjusted')
    def _compute_total_remaining(self):
        for record in self:
            record.total_remaining = record.total_amount - record.total_adjusted

    @api.depends('adjustment_line_ids.status')
    def _compute_total_month_adjusted(self):
        for record in self:
            record.total_month_adjusted = len(record.adjustment_line_ids.filtered(
                lambda line: line.status == 'adjusted'
            ))

    @api.depends('total_month', 'total_month_adjusted')
    def _compute_total_month_remaining(self):
        for record in self:
            record.total_month_remaining = record.total_month - record.total_month_adjusted

    def button_register_payment(self):
        for rec in self:
            # Find the first adjustment line in the 'due' state
            due_amount = rec.total_amount

            if not due_amount:
                raise UserError(_("There are no due_amount to register payment."))
            if not rec.journal_id:
                raise UserError(_("Please select a Journal"))
            if not rec.debit_account_id:
                raise UserError(_("Please select a debit account"))

            # Create the payment move (this assumes you have the necessary logic to create the move)
            move_vals = {
                'name': '/',
                'state': 'draft',
                'ref': f"Payment for {rec.name} - {rec.payment_schedule_id.name}",
                'date': fields.Date.today(),
                'journal_id': rec.journal_id.id,
                'advance_to_third_party_id': rec.id,
                'line_ids': [
                    (0, 0, {
                        'account_id': rec.debit_account_id.id,
                        'name': f"Payment for {rec.name} - {rec.payment_schedule_id.name}",
                        'debit': due_amount,
                        'credit': 0.0,
                    }),
                    (0, 0, {
                        'account_id': rec.journal_id.default_account_id.id,
                        'name': f"Payment for {rec.name} - {rec.payment_schedule_id.name}",
                        'debit': 0.0,
                        'credit': due_amount,
                    }),
                ],
            }

            move = self.env['account.move'].sudo().create(move_vals)
            move.action_post()

            rec.payment_schedule_id.status = 'paid'

            rec.state = 'paid'
            rec.message_post(body=_(
                f"Payment is done for {rec.name} {rec.payment_schedule_id.name} ."
            ))

    def action_view_payment_moves(self):
        self.ensure_one()
        action = {
            'name': _('Account Moves'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('advance_to_third_party_id', '=', self.id)],
            'context': dict(self._context, create=False),
        }
        return action
