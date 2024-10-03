from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime


class IouSendBclWizard(models.TransientModel):
    _name = 'sent.back.wizard.iou'

    note = fields.Text(string='Note')

    def send_back_loan(self):
        iou_id = self.env.context.get('active_id')
        emp_iou = self.env['employee.iou.management'].browse(iou_id)
        if not emp_iou:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = emp_iou.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', emp_iou.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order='sequence desc', limit=1
        )

        if previous_stage:
            # Update the stage_id of the requisition to the previous stage

            # Log the send back action in approval history
            self.env['iou.approval.history'].create({
                'action_type': 'sent_back',
                'iou_id': iou_id,
                'stage_id': emp_iou.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            emp_iou.write({'stage_id': previous_stage.id})
        else:
            raise ValidationError(_("No previous stage found to send back."))


class IouAdjustment(models.TransientModel):
    _name = 'iou.adjustment.wizard'

    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee Name', readonly=True
    )
    iou_id = fields.Many2one('employee.iou.management', string="IOU Number", readonly=True)

    iou_amount = fields.Float(string='IOU Amount')
    department_name = fields.Many2one(
        'hr.department',
        string='Department',
    )
    designation = fields.Many2one('hr.job', string='Job Position')

    amount_to_adjust = fields.Float(string='Adjusted Amount', compute='_compute_amount')

    bill_amount = fields.Float(string='Bill Amount')

    reason_of_iou = fields.Text(string='Iou Reason', required=True, readonly=True)

    iou_account_id = fields.Many2one('account.account', string="Iou Account", tracking=True, store=True)
    adjustment_account_id = fields.Many2one('account.account', string='Iou Adjust Account', required=True, stoer=True,
                                            tracking=True)
    payment_journal_id = fields.Many2one('account.journal', string='Payment Journal', required=True, store=True,
                                         tracking=True)

    @api.depends('iou_amount', 'bill_amount')
    def _compute_amount(self):
        for record in self:
            if record.bill_amount > record.iou_amount:
                record.amount_to_adjust = record.bill_amount - record.iou_amount
            else:
                record.amount_to_adjust = record.iou_amount - record.bill_amount

    # if the bill amount is less then IOU Amount
    def to_receive(self):
        for iou in self:

            if iou.bill_amount >= iou.iou_amount:
                raise UserError(_("The bill amount must be less than the IOU amount to proceed."))

            
            if not iou.iou_account_id or not iou.payment_journal_id:
                raise UserError(_('Please select both IOU Account and Payment Journal to create journal entries.'))

            # Prepare the journal entry values
            move_vals = {
                'ref': iou.iou_id.name,  # Reference to the loan name
                'date': fields.Date.context_today(self),  # Use the current date
                'journal_id': iou.payment_journal_id.id,  # Payment journal
                'line_ids': [
                    # Debit entry for the Loan Account
                    (0, 0, {
                        'account_id': iou.payment_journal_id.id,
                        'name': _('Iou disbursement for %s') % iou.employee_id.name,
                        'debit': iou.amount_to_adjust,  # Debit the loan amount with interest
                        'credit': 0.0,
                    }),
                    # Credit entry for the Payment Journal
                    (0, 0, {
                        'account_id': iou.adjustment_account_id.id,
                        'name': _('Iou disbursement for %s') % iou.employee_id.name,
                        'credit': iou.amount_to_adjust,  # Credit the loan amount with interest
                        'debit': 0.0,
                    }),
                ],
            }

            # Create the account move (journal entry)
            move = self.env['account.move'].create(move_vals)

            # Post the journal entry to validate it
            move.action_post()
        self.env['employee.iou.line'].create({
            'iou_id': self.iou_id.id,  # Reference the first IOU record if multiple records are processed
            'repay_date': datetime.today(),  # Set current date as repayment date
            'repay_amount': self.amount_to_adjust,  # Use the amount to adjust as repayment
            'employee_id': self.employee_id.id,  # Reference the employee
            'account_move_id': move.id,
        })

    def to_pay(self):
        for iou in self:
            if not iou.adjustment_account_id or not iou.payment_journal_id:
                raise UserError(_('Please select both IOU Account and Payment Journal to create journal entries.'))

            # Prepare the journal entry values
            move_vals = {
                'ref': iou.iou_id.name,  # Reference to the loan name
                'date': fields.Date.context_today(self),  # Use the current date
                'journal_id': iou.payment_journal_id.id,  # Payment journal
                'line_ids': [
                    # Debit entry for the Loan Account
                    (0, 0, {
                        'account_id': iou.payment_journal_id.default_account_id.id,
                        'name': _('Iou disbursement for %s') % iou.employee_id.name,
                        'debit': iou.amount_to_adjust,  # Debit the loan amount with interest
                        'credit': 0.0,
                    }),
                    # Credit entry for the Payment Journal
                    (0, 0, {
                        'account_id': iou.adjustment_account_id.id,
                        'name': _('Iou disbursement for %s') % iou.employee_id.name,
                        'credit': iou.amount_to_adjust,  # Credit the loan amount with interest
                        'debit': 0.0,
                    }),
                ],
            }

            # Create the account move (journal entry)
            move = self.env['account.move'].create(move_vals)

            # Post the journal entry to validate it
            move.action_post()
