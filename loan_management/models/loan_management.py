from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime
from dateutil.relativedelta import relativedelta


class EmployeeLoanManagement(models.Model):
    _name = 'employee.loan.management'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Employee Loan Management Process'

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee Name',
        default=lambda self: self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1),
        auto_join=True,
        readonly=False
    )
    loan_type = fields.Selection([
        ('personal', "Personal"),
        ('education', "Education"),
        ('staff', "Staff"),
        ('special', "Special"),
        ('child', "Child"),
        ('motorcycle', "Motorcycle"),
        ('home', "Home"),
    ], default='staff', string="Loan Type", tracking=True, required=True, readonly=False)
    apply_interest = fields.Boolean(string='Interest Applicable', tracking=True)
    rate_of_interest = fields.Float(string='Rate Of interest')
    installment_amount = fields.Integer(size=100, string='Installment Amount', required=True,
                                        states={'draft': [('invisible', False)], 'confirm': [('readonly', True)],
                                                'approval_pending': [('readonly', True)],
                                                'disbursed': [('readonly', True)]})
    number_of_installment = fields.Integer(string='Number Of Installment', compute='_compute_number_of_installments',
                                           store=True)
    loan_amount_with_interest = fields.Float(string="Loan Amount (with Interest)",
                                             compute='_compute_loan_amount_with_interest', store=True)

    loan_amount = fields.Float(string='Loan Amount')
    due_days = fields.Integer(string='Due Days', default=1)
    repayment_date = fields.Date(
        'Repayment Date',
        required=True,
        default=fields.Date.today,  # Updated default value
        states={
            'draft': [('invisible', False)],
            'confirm': [('readonly', True)],
            'approval_pending': [('readonly', True)],
            'disbursed': [('readonly', True)]
        }
    )
    period_type = fields.Selection([
        ('days', "Days"),
        ('months', "Months"),
        ('years', "Years"),
    ], default='days', string="Period", tracking=True, required=False, readonly=False)

    state = fields.Selection([
        ('draft', "Draft"),
        ('confirm', "Confirm"),
        ('approval_pending', "Approval Pending"),
        ('done', "Approved"),
        ('disbursed', "Disbursed"),
        ('cancel', "Cancel"),
    ], default='draft', string="State", tracking=True, required=True, readonly=True)

    line_ids = fields.One2many(
        comodel_name='employee.loan.management.line', inverse_name='loan_id',
        string="Loan Line", copy=True, auto_join=True, tracking=True
    )

    stage_id = fields.Many2one(
        "approval.line",
        "Approval Stage",
        copy=False,
        tracking=True,
        default=lambda self: self.env["approval.line"].search(
            [('config_id.approval_type', '=', 'loan')],
            order="sequence asc",
            limit=1,
        ),
    )

    loan_approval_history_ids = fields.One2many(
        comodel_name='loan.approval.history',
        inverse_name='loan_id',
        string="Approval History",
        copy=True, auto_join=True)

    disbursement_date = fields.Datetime('Disbursement Date', readonly=True, copy=False,
                                        states={'draft': [('invisible', True)], 'applied': [('invisible', True)],
                                                'approved': [('readonly', True)], 'disbursed': [('readonly', True)]})

    remaining_loan_amount = fields.Float(string="Remaining Loan", digits=(15, 2), readonly=True,
                                         compute='_compute_loan_amount_with',
                                         states={'draft': [('invisible', True)], 'confirm': [('invisible', True)],
                                                 'approved': [('invisible', False)],
                                                 'disbursed': [('invisible', False)]})

    loan_journal_id = fields.Many2one('account.account', string='Loan Account', required=False, stoer=True,
                                      tracking=True)

    payment_journal_id = fields.Many2one('account.journal', string='Payment Journal', required=False, store=True,
                                         tracking=True)
    disbursed_date = fields.Datetime(string='Disbursed Date', readonly=True, tracking=True)
    adjustment_account_id = fields.Many2one('account.account', string='Loan Adjust Account', required=False, stoer=True,
                                            tracking=True)
    account_move_id = fields.Many2one('account.move', string='Loan Journal Entry', tracking=True, readonly=True)

    @api.depends('line_ids', 'loan_amount')
    def _compute_loan_amount_with(self):
        for loan in self:
            loan.remaining_loan_amount = sum([l.installment for l in loan.line_ids if l.state == 'pending'])

    # Compute method to calculate the loan amount with interest
    @api.depends('loan_amount', 'rate_of_interest', 'apply_interest')
    def _compute_loan_amount_with_interest(self):
        for loan in self:
            if loan.apply_interest and loan.rate_of_interest > 0:
                # Calculate the interest amount
                interest_amount = loan.loan_amount * (loan.rate_of_interest)

                # Add interest to the base loan amount and round it to 2 decimal places
                self.loan_amount_with_interest = round(loan.loan_amount + interest_amount)
            else:
                # No interest applied, use the base loan amount
                self.loan_amount_with_interest = loan.loan_amount

    @api.model
    def create(self, vals):
        # Generate the sequence number
        if vals.get('name', '/') == '/':
            requested_date = datetime.today().date()
            new_seq = self.env['ir.sequence'].next_by_code('employee.loan.management', requested_date) or '/'
            # Add your custom string to the sequence number
            custom_string = 'loan-year-'  # Example custom string
            vals['name'] = new_seq

        # Create the loan
        loan_manage = super(EmployeeLoanManagement, self).create(vals)

        return loan_manage

    def action_confirm(self):
        self.state = 'confirm'

    @api.depends('line_ids')
    def _compute_number_of_installments(self):
        for loan in self:
            loan.number_of_installment = len(loan.line_ids)

    def generate_schedules(self):
        for loan in self:
            if loan.installment_amount > 0 and loan.repayment_date and len(loan.line_ids) == 0:
                repayment_date = loan.repayment_date
                loan.line_ids.unlink()

                # Use the computed loan amount with or without interest
                p_amount = loan.loan_amount_with_interest

                i = 1
                while p_amount > 0:
                    vals = {
                        'employee_id': loan.employee_id.id,
                        'schedule_date': repayment_date,
                        'installment': min(p_amount, loan.installment_amount),
                        'num_installment': i,
                        'loan_id': loan.id
                    }
                    loan.line_ids.create(vals)
                    i += 1
                    p_amount -= loan.installment_amount
                    repayment_date = repayment_date + relativedelta(months=1)  # Increment repayment date

    def approve_loan(self):
        for record in self:
            # Validation: Check if there are any product lines in the requisition
            if not record.line_ids:
                raise ValidationError(
                    _("No products added to the Employee Loan Approval. Please add loan to proceed."))

            # Validation: Check if the approval config exists
            approval_config = self.env["approval.config"].search([("approval_type", "=", 'loan')], limit=1)
            if not approval_config:
                raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            current_stage_sequence = record.stage_id.sequence

            # Find the next stage based on the current stage's sequence
            next_stage = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',  # Ensure it's ascending to get the immediate next stage
                limit=1
            )

            # Prepare history data
            history_data = {
                'action_type': 'authorized',
                'loan_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }

            if next_stage:
                # Check if the next stage is the final stage
                final_stage = approval_config.approval_line_ids.filtered(lambda line: line.is_final())

                # If the next stage is the final stage, mark the requisition as done
                record.write({'stage_id': next_stage.id, 'state': 'approval_pending'})
                # record.line_ids.state = 'approval_pending'

                # Create the approval history record
                self.env['loan.approval.history'].create(history_data)
            elif record.state == 'approval_pending':
                record.write({'state': 'done'})
                # record.line_ids.state = 'done'
                self.env['loan.approval.history'].create(history_data)
            else:
                # If no next stage, raise an error (this should technically not happen)
                raise ValidationError(_("No Approval Remaining"))

    def send_back_note(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Send Back Note'),
            'res_model': 'sent.back.wizard.loan',  # The wizard model name remains the same
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                # 'default_model_name': self._name,  # Pass the model name dynamically
                'loan_id': self.id,  # Pass the current record ID dynamically
            },
        }

    def action_create_journal_entry(self):
        for loan in self:
            if not loan.loan_journal_id or not loan.payment_journal_id:
                raise UserError(_('Please select both Loan Account and Payment Journal to create journal entries.'))

            # Prepare the journal entry values
            move_vals = {
                'ref': loan.name,  # Reference to the loan name
                'date': fields.Date.context_today(self),  # Use the current date
                'journal_id': loan.payment_journal_id.id,  # Payment journal
                'line_ids': [
                    # Debit entry for the Loan Account
                    (0, 0, {
                        'account_id': loan.loan_journal_id.id,
                        'name': _('Loan disbursement for %s') % loan.employee_id.name,
                        'debit': loan.loan_amount_with_interest,  # Debit the loan amount with interest
                        'credit': 0.0,
                    }),
                    # Credit entry for the Payment Journal
                    (0, 0, {
                        'account_id': loan.payment_journal_id.default_account_id.id,
                        'name': _('Loan disbursement for %s') % loan.employee_id.name,
                        'credit': loan.loan_amount_with_interest,  # Credit the loan amount with interest
                        'debit': 0.0,
                    }),
                ],
            }

            # Create the account move (journal entry)
            move = self.env['account.move'].create(move_vals)

            # Post the journal entry to validate it
            move.action_post()

            # Store the created journal entry in the loan record
            loan.account_move_id = move.id

            # Optionally, update the loan state to reflect the creation of the journal entry
            loan.state = 'disbursed'
            loan.disbursed_date = datetime.today()

    def _cron_adjust_loan_lines(self):
        breakpoint()
        """ Cron job to adjust loan lines based on the schedule_date and state == 'pending' """
        today = datetime.today()
        # today.date()

        # Find all loan lines where the schedule_date is today and state is 'pending'
        loan_lines = self.env['employee.loan.management.line'].search([
            ('schedule_date', '=', today.date()),
            ('state', '=', 'pending')
        ])

        for line in loan_lines:
            loan = line.loan_id

            # Ensure loan has the required accounts
            if not loan.adjustment_account_id or not loan.loan_journal_id:
                continue  # Skip if the loan doesn't have the necessary accounts

            # Prepare the journal entry values
            move_vals = {
                'ref': loan.name,
                'date': today,
                'journal_id': loan.payment_journal_id.id,  # Payment journal for the entry
                'line_ids': [
                    # Debit the adjustment account
                    (0, 0, {
                        'account_id': loan.adjustment_account_id.id,
                        'name': _('Loan Adjustment for %s (Loan Line ID: %s)') % (loan.employee_id.name, line.id),
                        'debit': line.installment,
                        'credit': 0.0,
                    }),
                    # Credit the loan account
                    (0, 0, {
                        'account_id': loan.loan_journal_id.id,
                        'name': _('Loan Adjustment for %s (Loan Line ID: %s)') % (loan.employee_id.name, line.id),
                        'debit': 0.0,
                        'credit': line.installment,
                    }),
                ],
            }

            # Create the account move (journal entry)
            move = self.env['account.move'].create(move_vals)

            # Post the journal entry to finalize it
            move.action_post()
            line.account_move_id = move.id
            # Mark the loan line as 'done'
            line.state = 'done'

            # Optional: Log an activity or history for the adjustment
            self.env['loan.approval.history'].create({
                'action_type': 'adjusted',
                'loan_id': loan.id,
                'stage_id': loan.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
            })


class EmployeeLoanManagementLine(models.Model):
    _name = 'employee.loan.management.line'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Employee Loan Management Line'

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    schedule_date = fields.Date(string="Schedule Date")
    installment = fields.Float(size=100, string='Installment Amount', readonly=True)
    num_installment = fields.Integer(string="Installment No")

    """ Relational Fields """
    loan_id = fields.Many2one(comodel_name='employee.loan.management', ondelete='cascade', required=True, index=True,
                              copy=False, tracking=True)

    employee_id = fields.Many2one('hr.employee', string="Employee", ondelete='cascade')

    """ All Selection fields """
    state = fields.Selection([
        ('pending', "Pending"),
        ('done', "Done")
    ], default='pending')

    account_move_id = fields.Many2one('account.move', string='Loan Line Entry', tracking=True, readonly=True)

    # @api.model
    # def create(self, vals):
    #     # Generate the sequence number
    #     if vals.get('name', '/') == '/':
    #         requested_date = datetime.today().date()
    #         new_seq = self.env['ir.sequence'].next_by_code('employee.loan.management.line', requested_date) or '/'
    #         # Add your custom string to the sequence number
    #         custom_string = 'loan-year-'  # Example custom string
    #         vals['name'] = new_seq
    #
    #     # Create the loan
    #     loan_manage_line = super(EmployeeLoanManagementLine, self).create(vals)
    #
    #     return loan_manage_line

    @api.model
    def create(self, vals):
        # Check if loan_id exists in vals
        loan_id = vals.get('loan_id')
        if not loan_id:
            raise ValidationError(_("Loan ID must be provided to create a loan line."))

        # Find the loan record using loan_id
        loan = self.env['employee.loan.management'].browse(loan_id)

        # Get the count of lines that already exist for this loan
        existing_lines = self.env['employee.loan.management.line'].search_count([('loan_id', '=', loan_id)])

        # Generate the sequence number for this line (start from 1 for each loan)
        next_line_number = existing_lines + 1

        # Generate the sequence in the format 'Loan-XXXX/1' where XXXX is the loan reference
        vals['name'] = f"{loan.name}/{next_line_number}"

        # Create the loan line
        loan_manage_line = super(EmployeeLoanManagementLine, self).create(vals)

        return loan_manage_line


class LoanApproval(models.Model):
    _name = 'loan.approval.history'
    _rec_name = 'loan_id'
    _description = 'Approval History'

    date = fields.Datetime('Date', default=fields.Datetime.now)
    stage_id = fields.Many2one('approval.line', string='Approval Stage')
    user_id = fields.Many2one('res.users', 'Action Taken By', default=lambda self: self.env.user)
    action_type = fields.Selection(
        [
            ('authorized', 'Authorized'),
            ('sent_back', 'Sent Back'),
            ('review', 'Review'),
            ('adjusted', 'Adjusted'),
        ],
        required=True
    )
    loan_id = fields.Many2one(
        comodel_name='employee.loan.management',
        string="Employee Loan Management",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )

    note = fields.Text('Note', translate=True)


class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('loan', 'Loan')], ondelete={'loan': 'set default'})
