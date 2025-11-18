from datetime import datetime, timedelta
from markupsafe import Markup

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError


class EmployeeIouManagement(models.Model):
    _name = 'employee.iou.management'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Employee IOU Management Process'
    _order = 'name desc'

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee Name',
        default=lambda self: self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1),
        auto_join=True,
        readonly=False,
        required=True
    )
    employee_identification = fields.Char(related='employee_id.employee_identification', string='Employee ID')
    department_name = fields.Many2one(
        'hr.department',
        string='Department',
        default=lambda self: self._get_default_department(),
    )
    designation = fields.Many2one('hr.job', string='Job Position')

    borrow_amount = fields.Float(string='Borrow Amount')

    period_type = fields.Selection([
        ('days', "Days"),
        ('months', "Months"),
        ('years', "Years"),
    ], default='days', string="Period", tracking=True, required=False, readonly=False)

    state = fields.Selection([
        ('draft', "Draft"),
        ('manager_approve', "Manager Approve"),
        ('approval_pending', "Approval Pending"),
        ('done', "Approved"),
        ('disbursed', "Disbursed"),
        ('adjusted', 'Adjusted'),
        ('cancel', "Cancel"),
    ], default='draft', string="State", tracking=True, required=True, readonly=True)

    stage_id = fields.Many2one(
        "approval.line",
        "Approval Stage",
        copy=False,
        tracking=True,
        default=lambda self: self.env["approval.line"].search(
            [('config_id.approval_type', '=', 'iou')],
            order="sequence asc",
            limit=1,
        ),
    )

    line_ids = fields.One2many(
        comodel_name='employee.iou.line', inverse_name='iou_id',
        string="IOU Line", copy=True, auto_join=True, tracking=True
    )

    iou_approval_history_ids = fields.One2many(
        comodel_name='iou.approval.history',
        inverse_name='iou_id',
        string="Approval History",
        copy=True, auto_join=True)
    iou_account_id = fields.Many2one('account.account', string="Iou Account", tracking=True, store=True)
    payment_journal_id = fields.Many2one('account.journal', string='Payment Journal', required=False, store=True,
                                         tracking=True)
    disbursed_date = fields.Date(string='Disbursed Date', readonly=False, tracking=True, default=fields.Date.today)
    adjustment_date = fields.Date(string='Adjustment Date', tracking=True)
    adjustment_account_id = fields.Many2one('account.account', string='Iou Adjust Account', required=False, store=True,
                                            tracking=True)
    account_move_id = fields.Many2one('account.move', string='IOU Journal Entry', tracking=True, readonly=False)

    reason_of_iou = fields.Text(string='Iou Reason', required=True, tracking=True)
    total_expense = fields.Float(string='Total Expense', compute='_compute_total_expense')
    repayment_journal_id = fields.Many2one('account.journal', string='Repayment Journal', domain="[('type', 'in', ('bank', 'cash'))]")
    iou_journal_id = fields.Many2one('account.journal', string='IOU Journal', domain="[('type', '=', 'general')]")
    adjustment_move_id = fields.Many2one('account.move', string='Adjustment Journal Entry')
    analytic_account_id = fields.Many2one('account.analytic.account', string='Cost Center')
    return_date = fields.Date(string='Return Date', default=datetime.today() + timedelta(days=7))
    is_send_mail = fields.Boolean(string='Is send mail', default=False)
    created_by = fields.Many2one('hr.employee', string="Created By", default=lambda self: self.env.user.employee_id)
    is_user_approver = fields.Boolean(compute='_compute_is_user_approver')
    remaining_amount = fields.Float(compute='_compute_remaining_amount', store=True)
    return_day = fields.Integer(string='Return Day', default=7)
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse', compute='_compute_warehouse_id', store=True)

    @api.depends('analytic_account_id')
    def _compute_warehouse_id(self):
        for rec in self:
            warehouse = self.env['stock.warehouse'].search([('analytic_account_id', '=', rec.analytic_account_id.id)],
                                                           limit=1)
            rec.warehouse_id = warehouse if warehouse else False


    def action_manager_approve(self):
        for rec in self:
            # Check if the user is a manager or in the admin group
            if not self.env.user.has_group(
                    'employee_iou.group_iou_admin') and rec.employee_id.parent_id.user_id != self.env.user:
                raise ValidationError(
                    "You are not authorized to approve this IOU. Only a manager or admin can take this action.")

            # Ensure the current state is 'manager_approve'
            if rec.state != 'manager_approve':
                raise ValidationError("This action is only allowed when the IOU is in the 'Manager Approve' state.")

            # Transition the state
            rec.state = 'approval_pending'

            # Log history data
            history_data = {
                'action_type': 'authorized',
                'iou_id': rec.id,
                'stage_id': rec.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }
            self.env['iou.approval.history'].create(history_data)

    @api.onchange('return_day')
    def onchange_return_day(self):
        for rec in self:
            rec.return_date = rec.disbursed_date + timedelta(days=rec.return_day)

    @api.depends('borrow_amount', 'total_expense', 'state')
    def _compute_remaining_amount(self):
        for record in self:
            if record.state == 'adjusted':
                record.remaining_amount = 0
            else:
                record.remaining_amount = record.borrow_amount - record.total_expense

    @api.constrains('borrow_amount')
    def check_borrow_amount(self):
        for rec in self:
            if rec.borrow_amount <= 0:
                raise ValidationError(_('Amount must be greater than zero'))

    def action_cron_iou_return_date(self):
        """Employee IOU Send mail if state_id is disbursed and return_date Exceed"""
        for rec in self.search([
            '&', ('state', '=', 'disbursed'), ('return_date', '<=', fields.Date.today()), ('return_date', '!=', False)
        ]):
            rec.action_send_email()

    def action_send_email(self):
        """Send mail for iou for return date"""
        self.ensure_one()
        template = self.env.ref('employee_iou.employee_iou_mail_template')

        if not template:
            raise UserError("Email template not found!")

        if not (self.employee_id.work_email and self.created_by.work_email) and self.is_send_mail:
            return
        self.is_send_mail = True
        template.send_mail(
            self.id,
            email_values={
                'email_to': self.employee_id.work_email,
                'email_cc': self.created_by.work_email,
                'subject': "Employee IOU Return date mail",
                'body_html': Markup(
                    f"""Dear Sir / Madam,  
                        <p>
                            Your Employee IOU Return Date Over ({self.return_date})!
                        </p>
                    """
                ),
            },
            force_send=True
        )

    @api.depends('line_ids', 'line_ids.account_id', 'line_ids.expense_amount')
    def _compute_total_expense(self):
        for record in self:
            record.total_expense = sum(record.line_ids.mapped('expense_amount'))

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        """Automatically update the designation (job position) based on the selected employee."""
        if self.employee_id:
            self.designation = self.employee_id.job_id.id
            self.department_name = self.employee_id.department_id.id
        else:
            self.designation = False  # Clear the field if no employee is selected

    def _get_default_department(self):
        employee = self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)
        return employee.department_id.id if employee else False

    @api.model
    def create(self, vals):
        # Generate the sequence number
        if vals.get('name', '/') == '/':
            requested_date = datetime.today().date()
            new_seq = self.env['ir.sequence'].next_by_code('employee.iou.management', requested_date) or '/'
            # Add your custom string to the sequence number
            custom_string = 'loan-year-'  # Example custom string
            vals['name'] = new_seq

        # Here IOU can create if already iou not in (adjusted and cancel) state
        # iou_objs = self.env['employee.iou.management'].search(
        #     ["&", ("created_by", "=", vals.get('created_by')), ("state", "not in", ["adjusted", "cancel"])], limit=1
        # )
        # if iou_objs:
        #     raise ValidationError(_("Already a IOU is pending for Adjusted!"))

        # Create the loan
        return super(EmployeeIouManagement, self).create(vals)

    @api.constrains('employee_id')
    def _check_employee_id(self):
        for rec in self:
            existing_iou = self.env['employee.iou.management'].sudo().search([('employee_id', '=', rec.employee_id.id),
                                                                              ('id', '!=', rec.id),
                                                                              ("state", "not in", ["adjusted", "cancel"])])
            if len(existing_iou) > 0:
                raise ValidationError(_("Already a IOU is pending for Adjusted!"))

    def action_confirm(self):
        if self.borrow_amount == 0.0:
            raise ValidationError(_("You need to input Borrow Amount!"))
        self.state = 'manager_approve'

    def _compute_is_user_approver(self):
        for rec in self:
            is_erp_manager = False
            has_approval_access = self.env.user in rec.stage_id.user_ids

            # Check if the current user is in the 'erp_manager' group
            erp_manager_group = self.env.ref('base.group_erp_manager')
            if erp_manager_group and self.env.user in erp_manager_group.users:
                is_erp_manager = True

            rec.is_user_approver = has_approval_access or is_erp_manager

    def approve_iou(self):
        for record in self:
            # Validation: Check if the approval config exists
            approval_config = self.env["approval.config"].search([("approval_type", "=", 'iou')], limit=1)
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
                'iou_id': record.id,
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
                self.env['iou.approval.history'].create(history_data)
            elif record.state == 'approval_pending':
                record.write({'state': 'done'})
                # record.line_ids.state = 'done'
                self.env['iou.approval.history'].create(history_data)
            else:
                # If no next stage, raise an error (this should technically not happen)
                raise ValidationError(_("No Approval Remaining"))

    def action_adjust(self):
        if self.state == 'disbursed' and not self.analytic_account_id:
            raise ValidationError(_("You need to add Const Center."))

        if not self.adjustment_date:
            raise ValidationError(_("Please input the adjustment date first"))

        if self.state == 'disbursed' and self.analytic_account_id:
            if not self.repayment_journal_id:
                raise ValidationError(_('Input Repayment Journal First!!!'))
            lines = []
            for expense_line in self.line_ids:
                lines += [(0, 0, {
                    'name': "{}-{}-{}".format(self.name, self.employee_id.name, expense_line.remarks),
                    'account_id': expense_line.account_id.id,
                    'journal_id': self.iou_journal_id.id,
                    'date': expense_line.expense_date,
                    'debit': expense_line.expense_amount,
                    'credit': 0,
                    'analytic_distribution': {self.analytic_account_id.id: 100},
                })]

            iou_credit = {
                'name': "{}-{}-{}".format(self.name, self.employee_id.name, self.reason_of_iou or ''),
                'account_id': self.iou_account_id.id,
                'date': fields.Datetime.now(),
                'debit': 0,
                'credit': self.borrow_amount,
                'analytic_distribution': {self.analytic_account_id.id: 100},
            }

            lines += [(0, 0, iou_credit)]

            payment_line = {
                'name': 'IOU Adjustment-' + "{}-{}-{}".format(self.name, self.employee_id.name, self.reason_of_iou or ''),
                'account_id': self.repayment_journal_id.default_account_id.id,
                'date': fields.Date.context_today(self),
                'debit': 0,
                'credit': 0,
                'analytic_distribution': {self.analytic_account_id.id: 100},
            }
            if self.borrow_amount < self.total_expense:
                payment_line.update({'credit': self.total_expense - self.borrow_amount})
                lines += [(0, 0, payment_line)]

            elif self.borrow_amount > self.total_expense:

                payment_line.update({'debit': self.borrow_amount - self.total_expense})
                lines += [(0, 0, payment_line)]
            elif self.borrow_amount == self.total_expense:
                pass

            move = self.env['account.move'].create({
                'narration': self.name,
                'ref': self.name,
                'journal_id': self.iou_journal_id.id,
                'date': self.adjustment_date,
                'line_ids': lines
            })
            move.action_post()
            self.adjustment_move_id = move.id
            self.state = 'adjusted'
            self.remaining_amount = 0

    def send_back_note(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Send Back Note'),
            'res_model': 'sent.back.wizard.iou',  # The wizard model name remains the same
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                # 'default_model_name': self._name,  # Pass the model name dynamically
                'iou_id': self.id,  # Pass the current record ID dynamically
            },
        }

    def cancel_iou(self):
        for rec in self:
            if rec.state == 'disbursed':
                # show record name in error
                raise ValidationError(
                    _("The IOU '%s' is already disbursed. You cannot cancel this record.")
                    % rec.display_name
                )
            else:
                rec.write({'state': 'cancel'})


    def action_create_journal_entry(self):
        for iou in self:
            if not iou.iou_account_id or not iou.payment_journal_id or not iou.iou_journal_id:
                raise UserError(_('Please select both IOU Account and Payment Journal to create journal entries.'))

            # Prepare the journal entry values
            move_vals = {
                'ref': iou.name,  # Reference to the loan name
                'date': iou.disbursed_date,  # Use the current date
                'journal_id': iou.iou_journal_id.id,  # Payment journal
                'line_ids': [
                    # Debit entry for the Loan Account
                    (0, 0, {
                        'account_id': iou.iou_account_id.id,
                        'name': "{}-{}-{}".format(iou.name, iou.employee_id.name, iou.reason_of_iou, ''),
                        'debit': iou.borrow_amount,  # Debit the loan amount with interest
                        'credit': 0.0,
                        'analytic_distribution': {self.analytic_account_id.id: 100},
                    }),
                    # Credit entry for the Payment Journal
                    (0, 0, {
                        'account_id': iou.payment_journal_id.default_account_id.id,
                        'name': "{}-{}-{}".format(iou.name, iou.employee_id.name, iou.reason_of_iou, ''),
                        'credit': iou.borrow_amount,  # Credit the loan amount with interest
                        'debit': 0.0,
                        'analytic_distribution': {self.analytic_account_id.id: 100},
                    }),
                ],
            }

            # Create the account move (journal entry)
            move = self.env['account.move'].create(move_vals)

            # Post the journal entry to validate it
            move.action_post()

            # Store the created journal entry in the loan record
            iou.account_move_id = move.id

            # Optionally, update the loan state to reflect the creation of the journal entry
            iou.state = 'disbursed'
            # iou.disbursed_date = datetime.today()

    def adjust_amount(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('IOU Adjustment'),
            'res_model': 'iou.adjustment.wizard',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {},
        }


class IouApproval(models.Model):
    _name = 'iou.approval.history'
    _rec_name = 'iou_id'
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
    iou_id = fields.Many2one(
        comodel_name='employee.iou.management',
        string="Employee IOu Management",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )
    note = fields.Text('Note', translate=True)


class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('iou', 'IOU')], ondelete={'iou': 'set default'})


class EmpIouLine(models.Model):
    _name = 'employee.iou.line'
    _description = 'EmpIouLine'

    account_id = fields.Many2one('account.account', string='Expense Account')
    expense_date = fields.Date(string='Expense Date')
    expense_amount = fields.Float(string='Expense Amount')
    remarks = fields.Text(string='Remarks')
    iou_id = fields.Many2one(
        comodel_name='employee.iou.management', ondelete='cascade',
        required=True, index=True, copy=False, tracking=True
    )


