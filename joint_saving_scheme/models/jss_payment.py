from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
import logging

_logger = logging.getLogger(__name__)


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('jss_payment', 'JSS Payment')],
                                     ondelete={'jss_payment': 'set default'})


# class IncentiveConfiguration(models.TransientModel):
#     _inherit = 'res.config.settings'
#
#     minimum_sales_quantity = fields.Integer(string=' Minimum Sales Quantity for Incentive eligibility',
#                                             config_parameter='aisp_incentive.minimum_sales_quantity')
#
#     jss_journal = fields.Many2one('account.journal',
#                                   string='JSS Journal',
#                                   domain=[('type', 'in', ('bank', 'cash'))],
#                                   config_parameter='joint_saving_scheme.jss_journal',
#                                   help='journal associated with JSS Journal configuration.', )
#
#     jss_expense_account = fields.Many2one('account.account',
#                                           string='JSS Expense Account',
#                                           domain=[('account_type', '=', 'expense')],
#                                           config_parameter='joint_saving_scheme.jss_expense_account',
#                                           help='Expense account for JSS Management', )
#

class JSSPayment(models.Model):
    _name = 'jss.payment'
    _description = 'Joint Saving Scheme payment'

    aisp_id = fields.Many2one('res.partner', string="AISP ID", tracking=True)
    opening_jss_amount = fields.Float(
        string='Opening JSS Amount',
        related='aisp_id.opening_jss_amount',
        store=True,
        readonly=True
    )
    total_jss_amount = fields.Float(
        string='Total JSS Amount',
        related='aisp_id.total_jss_amount',
        store=True,
        readonly=True
    )
    aisp_jss_interest = fields.Float(
        string='JSS Interest',
        related='aisp_id.jss_interest',
        store=True,
        readonly=True
    )
    available_jss_balance = fields.Float(
        string='Available JSS Balance',
        related='aisp_id.grand_total_jss',
        store=True,
        readonly=True
    )
    # payment_amount = fields.Float(string='Payment Amount')
    reference = fields.Char(string='Reference')
    jss_payment_date = fields.Datetime(string='JSS Payment Date', default=lambda self: fields.Datetime.now())
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', readonly=True, default='draft', tracking=True)
    journal_id = fields.Many2one('account.journal', string="Journal", help="Journal for Incentive",
                                 domain=[('type', 'in', ('bank', 'cash'))],
                                 default=lambda self: int(self.env['ir.config_parameter'].sudo().get_param(
                                     'aisp_incentive.incentive_journal')), required=True)

    debit_account_id = fields.Many2one('account.account', string="Debit Account", help="Debit Journal for Incentive",
                                       domain=[('account_type', '=', 'expense')],
                                       default=lambda self: int(self.env['ir.config_parameter'].sudo().get_param(
                                           'aisp_incentive.incentive_expense_account')), required=True)
    is_paid = fields.Boolean(string="Is Paid", default=False)
    move_id = fields.Many2one('account.move', string="Journal Entry", readonly=True)
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'jss_payment')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'jss_payment')
        ], order='sequence', limit=1).id,
                                        help="Current approval stage.")
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the JSS Payment is fully approved.")
    approval_history_line_ids = fields.One2many('jss.payment.approval.history', 'jss_payment_id',
                                                string="Approval History")

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'jss_payment'),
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
            self._log_approval_history(current_stage, next_stage)
            self.write({
                'is_approved': True,
                'state': 'approved'
            })
        # if next_stage.is_final():
        #     self.approval_stage_id = next_stage.id
        #     self.is_approved = True
        #     self.state = 'approved'
        # elif next_stage and self.env.user in next_stage.user_ids:
        #     self._log_approval_history(current_stage, next_stage)
        #     self.approval_stage_id = next_stage.id
        #     self.state = 'approval_pending'
        # elif next_stage and not self.env.user in next_stage.user_ids:
        #     raise UserError("You are not allowed to approve this stage.")

    def action_send_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'jss.payment.back.wizard',
            'view_id': self.env.ref('joint_saving_scheme.send_back_wizard_form_jss').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        # self._register_send_back()
        current_stage = self.approval_stage_id

        # Find the previous stage
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'jss_payment'),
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

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.ensure_one()
        self.env['jss.payment.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'jss_payment_id': self.id,
            'notes': notes
        })

    def button_register_payment(self):
        for record in self:
            # jss_journal = record.env['ir.config_parameter'].sudo().get_param('joint_saving_scheme.jss_journal')
            #
            # jss_expense_account = record.env['ir.config_parameter'].sudo().get_param(
            #     'joint_saving_scheme.jss_expense_account')
            #
            # if not jss_journal:
            #     raise UserWarning(_("Default Incentive Journal not set in Configuration"))
            # if not jss_expense_account:
            #     raise UserError(_("Default Incentive Expense Account not set in Configuration"))
            for rec in record:
                if rec.state != 'approved':
                    raise UserError("Please approve the incentive first.")
                available_jss_balance = rec.available_jss_balance
                if not available_jss_balance:
                    raise UserError(_("There are no incentive_amount to register payment."))

                # journal = record.env['account.journal'].sudo().browse(int(incentive_journal))

                move = record.env['account.move'].create({
                    'journal_id': record.journal_id.id,
                    'name': '/',
                    'state': 'draft',
                    'date': fields.date.today(),
                    'ref': f"JSS Payment for {rec.aisp_id.name}",
                    'line_ids': [(0, 0, {
                        'account_id': rec.debit_account_id.id,
                        'credit': 0,
                        'debit': available_jss_balance,
                        'name': rec.aisp_id.name,
                    }), (0, 0, {
                        'account_id': rec.journal_id.default_account_id.id,
                        'credit': available_jss_balance,
                        'debit': 0,
                        'name': rec.aisp_id.name,
                    })]
                })
                move.action_post()
                _logger.info('Incentive: %s is posted for ASC: %s' % (rec.aisp_id.name, rec.aisp_id.asc_id.name))
                rec.is_paid = True
                rec.move_id = move.id
                rec.reference = move.name
                return {
                    'type': 'ir.actions.act_window',
                    'name': _('Journal Entries'),
                    'res_model': 'account.move',
                    'view_mode': 'tree,form',
                    'domain': [('id', '=', move.id)],
                }


class ApprovalHistory(models.Model):
    _name = 'jss.payment.approval.history'
    _description = 'Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'capex_budget')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'capex_budget')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    jss_payment_id = fields.Many2one('jss.payment', string="JSS Payment")
    notes = fields.Text(string="Notes", readonly=True)
