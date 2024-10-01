from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime


class EmployeeIouManagement(models.Model):
    _name = 'employee.iou.management'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Employee IOU Management Process'

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee Name',
        default=lambda self: self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1),
        auto_join=True,
        readonly=False
    )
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
        ('confirm', "Confirm"),
        ('approval_pending', "Approval Pending"),
        ('done', "Approved"),
        ('disbursed', "Disbursed"),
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
    disbursed_date = fields.Datetime(string='Disbursed Date', readonly=True, tracking=True)
    adjustment_account_id = fields.Many2one('account.account', string='Iou Adjust Account', required=False, stoer=True,
                                            tracking=True)
    account_move_id = fields.Many2one('account.move', string='IOU Journal Entry', tracking=True, readonly=True)

    reason_of_iou = fields.Text(string='Iou Reason', required=True, tracking=True)

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        """Automatically update the designation (job position) based on the selected employee."""
        if self.employee_id:
            self.designation = self.employee_id.job_id.id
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

        # Create the loan
        iou_manage = super(EmployeeIouManagement, self).create(vals)

        return iou_manage

    def action_confirm(self):
        self.state = 'confirm'

    def approve_iou(self):
        for record in self:
            # Validation: Check if there are any product lines in the requisition
            # if not record.line_ids:
            #     raise ValidationError(
            #         _("No products added to the Employee Loan Approval. Please add loan to proceed."))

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

    def action_create_journal_entry(self):
        for iou in self:
            if not iou.iou_account_id or not iou.payment_journal_id:
                raise UserError(_('Please select both IOU Account and Payment Journal to create journal entries.'))

            # Prepare the journal entry values
            move_vals = {
                'ref': iou.name,  # Reference to the loan name
                'date': fields.Date.context_today(self),  # Use the current date
                'journal_id': iou.payment_journal_id.id,  # Payment journal
                'line_ids': [
                    # Debit entry for the Loan Account
                    (0, 0, {
                        'account_id': iou.iou_account_id.id,
                        'name': _('Iou disbursement for %s') % iou.employee_id.name,
                        'debit': iou.borrow_amount,  # Debit the loan amount with interest
                        'credit': 0.0,
                    }),
                    # Credit entry for the Payment Journal
                    (0, 0, {
                        'account_id': iou.payment_journal_id.default_account_id.id,
                        'name': _('Iou disbursement for %s') % iou.employee_id.name,
                        'credit': iou.borrow_amount,  # Credit the loan amount with interest
                        'debit': 0.0,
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
            iou.disbursed_date = datetime.today()

    def adjust_amount(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('IOU Adjustment'),
            'res_model': 'iou.adjustment.wizard',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'default_iou_id': self.id,
                'default_employee_id': self.employee_id.id,
                'default_department_name': self.department_name.id,  # Adjust if needed
                'default_designation': self.designation.id,
                'default_iou_amount': self.borrow_amount,  # Adjust if needed
                'default_reason_of_iou': self.reason_of_iou,
                'default_iou_account_id': self.iou_account_id.id,
                'default_payment_journal_id': self.payment_journal_id.id,
                'default_adjustment_account_id': self.adjustment_account_id.id,
            },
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

    employee_id = fields.Many2one('hr.employee', string="Employee")
    repay_amount = fields.Float(string="Pay Amount")
    repay_date = fields.Datetime(string='Pay Date', readonly=True, tracking=True)

    # Relational fields
    iou_id = fields.Many2one(comodel_name='employee.iou.management', ondelete='cascade', required=True, index=True,
                              copy=False, tracking=True)

    account_move_id = fields.Many2one('account.move', string='IOU Journal Entry', tracking=True, readonly=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('cancel', 'Cancelled'),
        ('confirm', 'Confirmed'),
        ('adjusted', "Adjusted")
    ], string='Status', default='draft', )
