from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
import logging

_logger = logging.getLogger(__name__)


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('jss_payment', 'JSS Payment')],
                                     ondelete={'jss_payment': 'set default'})


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    is_jss_paid = fields.Boolean(string='Is JSS Paid', default=False)


class JSSPayment(models.Model):
    _name = 'jss.payment'
    _description = 'Joint Saving Scheme payment'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    aisp_id = fields.Many2one('res.partner', string="AISP ID", tracking=True)
    opening_jss_amount = fields.Float(
        string='Opening JSS Amount',
        related='aisp_id.opening_jss_amount',
        store=True
    )
    # aisp jss informations
    opening_aisp_calculated_jss = fields.Float(
        string='AISP Calculated JSS',
        related='aisp_id.opening_aisp_calculated_jss',
        store=True
    )
    jss_interest_aisp = fields.Float(
        string='AISP JSS Interest',
        related='aisp_id.jss_interest_aisp',
        store=True
    )

    total_jss_by_aisp = fields.Float(
        string='Total AISP JSS',
        related='aisp_id.total_jss_by_aisp',
        store=True
    )
    cumulative_jss_by_aisp = fields.Float(
        string='AISP Contribution',
        related='aisp_id.cumulative_jss_by_aisp',
        store=True
    )
    remaining_jss_by_aisp = fields.Float(
        string='AISP Remaining JSS',
        compute='_compute_remaining_jss',
        default=0.0,
        store=True
    )

    opening_brac_calculated_jss = fields.Float(
        string='BRAC Calculated JSS',
        related='aisp_id.opening_brac_calculated_jss',
        store=True
    )

    # brac contributions
    total_jss_by_brac = fields.Float(
        string='Total BRAC JSS',
        related='aisp_id.total_jss_by_brac',
        store=True
    )
    jss_interest_brac = fields.Float(
        string='BRAC JSS Interest',
        related='aisp_id.jss_interest_brac',
        store=True
    )

    cumulative_jss_by_brac = fields.Float(
        string='BRAC Contribution',
        related='aisp_id.cumulative_jss_by_brac',
        store=True
    )
    remaining_jss_by_brac = fields.Float(
        string='BRAC Remaining JSS',
        compute='_compute_remaining_jss',
        default=0.0,
        store=True)
    aisp_total_calculated_jss = fields.Float(
        string='Aisp Total Calculated JSS',
        store=True
    )

    brac_total_calculated_jss = fields.Float(
        string='Brac Total Calculated JSS',
        store=True,
    )

    @api.depends('aisp_id')
    def _compute_remaining_jss(self):
        for record in self:
            sale_orders = self.env['sale.order'].sudo().search(
                [('partner_id', '=', record.aisp_id.id), ('state', '=', 'sale'), ('is_jss_paid', '=', False),
                 ('date_order', '>=', record.aisp_id.last_interest_calculated_at)])
            total_brac_contribution = sum(sale_orders.mapped('brac_contribution_jss'))
            total_aisp_contribution = sum(sale_orders.mapped('aisp_contribution_jss'))
            record.remaining_jss_by_aisp = total_aisp_contribution
            record.remaining_jss_by_brac = total_brac_contribution
            record.aisp_total_calculated_jss = total_aisp_contribution + record.opening_aisp_calculated_jss + record.jss_interest_aisp + record.cumulative_jss_by_aisp
            record.brac_total_calculated_jss = total_brac_contribution + record.opening_brac_calculated_jss + record.jss_interest_brac + record.cumulative_jss_by_brac

    effictive_brac_contribution = fields.Float(string='Effective BRAC Contribution', tracking=True)
    total_jss_amount = fields.Float(
        string='Total JSS Amount',
        related='aisp_id.total_jss_amount',
        store=True, tracking=True
    )
    available_jss_balance = fields.Float(
        string='Payable JSS Balance',
        compute='_compute_available_jss_balance', tracking=True
    )

    # retirement related fields
    retirement_date = fields.Date(string='Retirement Date', related='aisp_id.retirement_date', store=True)
    service_duration = fields.Float(string='Service Duration', related='aisp_id.service_duration', store=True)

    retirement_rule_line_id = fields.Many2one('brac.jss.retirement.rule.line', string='Retirement Rule Line')
    brac_conrtibution_percentage = fields.Float(string='BRAC Contribution Percentage')

    def button_available_jss_balance(self):
        retirement_rule = self.env['ir.config_parameter'].sudo().get_param(
            'joint_saving_scheme.jss_retirement_rule_id')
        if not retirement_rule:
            raise UserError(_('Please configure JSS Retirement Rule'))
        for record in self:
            retirement_percentage = self.env['brac.jss.retirement.rule.line'].sudo().search(
                [('retirement_jss_id', '=', int(retirement_rule)), ('from_year', '<=', record.service_duration),
                 ('to_year', '>=', record.service_duration)])
            if not retirement_percentage:
                raise UserError(_('No Retirement Percentage found for this service duration.'))
            record.retirement_rule_line_id = retirement_percentage
            percentage = retirement_percentage.brac_contribution_percentage
            record.brac_conrtibution_percentage = percentage
            record.effictive_brac_contribution = record.brac_total_calculated_jss * percentage / 100
            record.available_jss_balance = record.aisp_total_calculated_jss + record.effictive_brac_contribution

            # payment_amount = fields.Float(string='Payment Amount')

    @api.depends('aisp_total_calculated_jss', 'effictive_brac_contribution', 'brac_conrtibution_percentage')
    def _compute_available_jss_balance(self):
        for record in self:
            record.effictive_brac_contribution = record.brac_total_calculated_jss * record.brac_conrtibution_percentage / 100
            record.available_jss_balance = record.aisp_total_calculated_jss + record.effictive_brac_contribution

    reference = fields.Char(string='Reference')
    jss_payment_date = fields.Datetime(string='JSS Payment Date', default=lambda self: fields.Datetime.now())
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', default='draft', tracking=True)
    journal_id = fields.Many2one('account.journal', string="Journal", help="Journal for Incentive",
                                 domain=[('type', 'in', ('bank', 'cash'))],
                                 default=lambda self: int(self.env['ir.config_parameter'].sudo().get_param(
                                     'aisp_incentive.incentive_journal')), required=True, tracking=True)

    debit_account_id = fields.Many2one('account.account', string="Debit Account", help="Debit Journal for Incentive",
                                       domain=[('account_type', '=', 'expense')],
                                       default=lambda self: int(self.env['ir.config_parameter'].sudo().get_param(
                                           'aisp_incentive.incentive_expense_account')), required=True, tracking=True)
    is_paid = fields.Boolean(string="Is Paid", default=False)
    move_id = fields.Many2one('account.move', string="Journal Entry")
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'jss_payment')]",
                                        default=lambda self: self.env['approval.line'].search([
                                            ('config_id.approval_type', '=', 'jss_payment')
                                        ], order='sequence', limit=1).id,
                                        help="Current approval stage.", tracking=True)
    is_approved = fields.Boolean(string="Is Approved", default=False,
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
            if record.state != 'approved':
                raise UserError("Please approve the incentive first.")
            available_balance = record.available_jss_balance
            if not available_balance:
                record.button_available_jss_balance()
                # raise UserError(_("There are no incentive_amount to register payment."))

            move = self.env['account.move'].create({
                'journal_id': record.journal_id.id,
                'date': fields.date.today(),
                'ref': f"JSS Payment for {record.aisp_id.name}",
                'line_ids': [(0, 0, {
                    'account_id': record.debit_account_id.id,
                    'credit': 0,
                    'debit': available_balance,
                    'name': record.aisp_id.name,
                }), (0, 0, {
                    'account_id': record.journal_id.default_account_id.id,
                    'credit': available_balance,
                    'debit': 0,
                    'name': record.aisp_id.name,
                })]
            })
            move.action_post()
            record.is_paid = True
            record.move_id = move.id
            record.reference = move.name
            record.aisp_id.sale_order_ids.write({'is_jss_paid': True})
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
                                    domain="[('config_id.approval_type', '=', 'jss_payment')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'jss_payment')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    jss_payment_id = fields.Many2one('jss.payment', string="JSS Payment")
    notes = fields.Text(string="Notes", readonly=True)
