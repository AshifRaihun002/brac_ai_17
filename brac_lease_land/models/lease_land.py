from odoo import api, fields, models, _
from dateutil.relativedelta import relativedelta
from datetime import timedelta
from odoo.exceptions import ValidationError, UserError


class LeaseLand(models.Model):
    _name = 'lease.land'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Lease Land Module'
    _order = 'name desc'

    name = fields.Char(string="Ref", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    land_owner_name = fields.Char(string="Land Owner Name", help="Land Owner Name", tracking=True)
    land_area = fields.Char(string="Land Area", tracking=True)
    amount_of_land = fields.Float(string="Amount of Land", tracking=True)
    uom_id = fields.Many2one('uom.uom', string="UoM", required=True, tracking=True)
    plot = fields.Char(string="Plot", tracking=True, help="Plot of the Land")
    leasing_from = fields.Date(string="Leasing From", tracking=True, help="Leasing From Date", required=True)
    leasing_to = fields.Date(string="Leasing To", tracking=True, help="Leasing To Date", required=True)
    leasing_period = fields.Float(string="Leasing Period (In Years)", compute="_compute_leasing_period", store=True)
    total_price = fields.Float(string="Total Price", tracking=True, help="Total Price of the Land")
    advance_amount = fields.Float(string="Advance Amount", tracking=True, help="Advance Amount of the Land")
    advance_period = fields.Float(string="Advance Period (In Years)", tracking=True, help="Advance Period of the Land")
    due_amount = fields.Float(string="Due Amount", compute="_compute_due_amount", tracking=True,
                              help="Due Amount of the Land")
    installment_start_date = fields.Date(string="Installment Start Date", tracking=True,
                                         help="Installment Start Date of the Land")
    number_of_installment = fields.Integer(string="Number of Installment")
    payment_schedule_line_ids = fields.One2many("payment.schedule.line", "lease_land_id")

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'lease_land')]", readonly=True,
                                        help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].search(
                                            [('config_id.approval_type', '=', 'lease_land')],
                                            order="sequence asc", limit=1))
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the ncp process is fully approved.")
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved'),
                              ('cancel', 'Cancelled')],
                             string='Status', readonly=True, default='draft', tracking=True)
    approval_history_line_ids = fields.One2many('lease.land.approval.history', 'lease_land_id',
                                                string="Approval History")

    advance_to_third_party_count = fields.Integer(string='Advance to Third Party Count',
                                                  compute='_compute_advance_to_third_party')
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", tracking=True)
    installment_generated = fields.Boolean(string="Installment Generated", default=False, tracking=True)
    partner_id = fields.Many2one('res.partner', string="Land Owner", tracking=True)

    @api.constrains('leasing_from', 'leasing_to')
    def _check_leasing_period(self):
        for rec in self:
            if rec.leasing_from > rec.leasing_to:
                raise ValidationError(_("Leasing From Date must be less than Leasing To Date!"))

    @api.constrains('number_of_installment')
    def _check_number_of_installment(self):
        for rec in self:
            if rec. number_of_installment and rec.number_of_installment <= 0:
                raise ValidationError(_("Number of Installment must be greater than 0!"))

    @api.constrains('total_price')
    def _check_total_price(self):
        for rec in self:
            if rec. total_price and rec.total_price <= 0:
                raise ValidationError(_("Total Price must be greater than 0!"))

    @api.constrains('advance_amount')
    def _check_advance_amount(self):
        for rec in self:
            if rec. advance_amount and rec.advance_amount <= 0:
                raise ValidationError(_("Advance Amount must be greater than 0!"))

    def _compute_advance_to_third_party(self):
        for rec in self:
            rec.advance_to_third_party_count = self.env['advance.third.party'].search_count(
                [('lease_land_id', '=', rec.id)])

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['lease.land.approval.history'].create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'lease_land_id': self.id,
            'notes': notes
        })

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'lease_land'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)

        if next_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        elif not next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self.write({
                'is_approved': True,
                'state': 'approved'
            })

    def action_sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id

        # Find the previous stage
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'lease_land'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))

        # Check if the user is allowed to send back to the previous stage
        if previous_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'approval_pending'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def button_sent_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.sent.back.wizard.lease.land',
            'view_id': self.env.ref('brac_lease_land.sent_back_wizard_form').id,
            'target': 'new',
        }

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("lease.land")
        values['name'] = sequence

        res = super(LeaseLand, self).create(values)
        return res

    @api.depends('advance_amount', 'total_price')
    def _compute_due_amount(self):
        for rec in self:
            rec.due_amount = rec.total_price - rec.advance_amount

    @api.depends('leasing_from', 'leasing_to')
    def _compute_leasing_period(self):
        for record in self:
            if record.leasing_from and record.leasing_to:
                delta = relativedelta(record.leasing_to, record.leasing_from)
                record.leasing_period = delta.years + (delta.months / 12) + (delta.days / 365.25)
            else:
                record.leasing_period = 0

    def button_generate_payment_schedule(self):
        self.ensure_one()
        self.payment_schedule_line_ids.unlink()
        if not self.number_of_installment:
            raise ValidationError(_("Please enter number of installment!"))
        if not self.installment_start_date:
            raise ValidationError(_("Please enter the installment start date!"))

        if self.number_of_installment and self.total_price > 0:
            installment_date = self.installment_start_date
            installment_amount = self.total_price / self.number_of_installment
            for i in range(self.number_of_installment):
                sequence = self.name + '/' + 'PS-%03d' % (i + 1)
                self.payment_schedule_line_ids.create({
                    'name': sequence,
                    'amount': installment_amount,
                    'next_payment_date': installment_date,
                    'status': 'due',
                    'lease_land_id': self.id,
                })
                installment_date = installment_date + relativedelta(years=1)

            self.installment_generated = True

    def action_view_advance_to_third_party(self):
        self.ensure_one()
        action = {
            'name': _('Advance to Third Party'),
            'type': 'ir.actions.act_window',
            'res_model': 'advance.third.party',
            'view_mode': 'tree,form',
            'domain': [('lease_land_id', '=', self.id)],
            'context': dict(self._context, create=False),
        }
        return action

    def button_cancel(self):
        for rec in self:
            rec.state = 'cancel'


class PaymentScheduleLine(models.Model):
    _name = 'payment.schedule.line'
    _description = 'Payment Schedule Line'

    name = fields.Char(string="Payment Schedule No.", readonly=True)
    date_of_payment = fields.Date(string="Date of Payment", help="Date when this payment has been made")
    amount = fields.Float(string="Amount", help="Amount of this payment")
    next_payment_date = fields.Date(string=" Next Payment Date", help="Date when the next payment will be made")
    status = fields.Selection([('due', 'Due'), ('paid', 'Paid')])
    lease_land_id = fields.Many2one("lease.land")
    company_id = fields.Many2one("res.company", string="Company", readonly=True, tracking=True,
                                 default=lambda self: self.env.company)

    def button_register_payment(self):
        self.ensure_one()
        if not self.date_of_payment:
            raise UserError(_("Please provide the date of payment!"))
        self.env['advance.third.party'].sudo().create(
            {
                'total_amount': self.amount,
                'lease_land_id': self.lease_land_id.id,
                'bull_station_id': self.lease_land_id.bull_station_id.id,
                'partner_id': self.lease_land_id.partner_id.id,
                'payment_schedule_id': self.id,
                'date': self.date_of_payment,
            }
        )

        self.sudo().write({
            'status': 'paid'
        })

    def _send_next_lease_land_payment_date_mail(self):
        future_date = fields.Date.today() + timedelta(days=15)
        mail_template = self.env.ref('brac_lease_land.lease_land_payment_email_template')
        lease_land_mail_to_send = self.sudo().search(
            [("next_payment_date", "=", future_date)])
        for record in lease_land_mail_to_send:
            mail_template.send_mail(record.id, force_send=True)
