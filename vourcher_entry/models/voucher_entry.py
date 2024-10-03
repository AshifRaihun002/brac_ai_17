from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime


class VoucherEntry(models.Model):
    _name = 'voucher.entry'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Voucher Entry on Brac'

    VOUCHER_TYPES = [
        ('debit_voucher', 'Debit Voucher'),
        ('credit_voucher', 'Credit Voucher'),
        ('transfer_voucher', 'Transfer Voucher'),
        ('journal_voucher', 'Journal Voucher')
    ]

    voucher_type = fields.Selection(VOUCHER_TYPES, string="Voucher Type", required=True)
    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    location = fields.Char(string="Location")
    date = fields.Date(string="Date", default=fields.Date.context_today)
    amount = fields.Float(string="Amount")
    description = fields.Text(string="Description")
    account_id = fields.Many2one('account.account', string="Credit Account")
    journal_id = fields.Many2one('account.journal', string="Credit Journal")
    voucher_number = fields.Char(string="Voucher Number", readonly=True)
    payment_journal_id = fields.Many2one('account.journal', string='Credit Payment Journal', required=False, store=True,
                                         tracking=True)

    deb_account_id = fields.Many2one('account.account', string="Debit Account")
    deb_journal_id = fields.Many2one('account.journal', string="Debit Journal")
    deb_payment_journal_id = fields.Many2one('account.journal', string='Debit Payment Journal', required=False,
                                             store=True,
                                             tracking=True)
    to_journal_id = fields.Many2one('account.journal', string="From Journal")
    from_journal_id = fields.Many2one('account.journal', string="TO Journal")

    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),
        ('posted', 'Posted')
    ], default='draft', string="Status")

    @api.model
    def create(self, vals):
        """Override the create method to assign a sequence number dynamically based on voucher type."""
        if vals.get('name', '/') == '/':
            # Generate the sequence number based on the voucher type
            if vals['voucher_type'] == 'debit_voucher':
                sequence_code = 'debit.voucher'
            elif vals['voucher_type'] == 'credit_voucher':
                sequence_code = 'credit.voucher'
            else:
                sequence_code = 'transfer.voucher'

            # Generate the sequence number from the appropriate sequence code
            new_seq = self.env['ir.sequence'].next_by_code(sequence_code) or '/'
            # Format the sequence with custom logic, e.g., adding the current year
            custom_string = f'{vals["voucher_type"].replace("_", " ").title()}-'
            vals['name'] = f'{custom_string}{new_seq}'

        return super(VoucherEntry, self).create(vals)

    show_debit_fields = fields.Boolean(compute='_compute_show_fields', store=False)
    show_credit_fields = fields.Boolean(compute='_compute_show_fields', store=False)

    @api.depends('voucher_type')
    def _compute_show_fields(self):
        """Dynamically show/hide fields based on voucher type."""
        for record in self:
            if record.voucher_type == 'debit_voucher':
                record.show_debit_fields = True
                record.show_credit_fields = False
            elif record.voucher_type == 'credit_voucher':
                record.show_debit_fields = False
                record.show_credit_fields = True
            else:  # Transfer voucher
                record.show_debit_fields = False
                record.show_credit_fields = False

    @api.onchange('voucher_type')
    def _onchange_voucher_type(self):
        """Make fields mandatory or optional based on the voucher type."""
        if self.voucher_type == 'debit_voucher':
            self.deb_account_id = False
            self.deb_journal_id = False
            self.deb_payment_journal_id = False
        elif self.voucher_type == 'credit_voucher':
            self.account_id = False
            self.journal_id = False
            self.payment_journal_id = False

    def action_create_journal_entry(self):
        for voucher in self:
            # Check if the amount and necessary fields are filled based on the voucher type
            if not voucher.amount:
                raise UserError(_('Please ensure the Amount is set before creating a journal entry.'))

            # Set the journal_id based on the voucher type
            if voucher.voucher_type == 'debit_voucher':
                if not voucher.deb_account_id or not voucher.deb_journal_id or not voucher.deb_payment_journal_id:
                    raise UserError(_(
                        'Please ensure that Debit Account, Debit Journal, and Debit Payment Journal are set for Debit Vouchers.'))
                journal_id = voucher.deb_journal_id.id  # Assign the debit journal
            elif voucher.voucher_type == 'credit_voucher':
                if not voucher.account_id or not voucher.journal_id or not voucher.payment_journal_id:
                    raise UserError(_(
                        'Please ensure that Credit Account, Credit Journal, and Credit Payment Journal are set for Credit Vouchers.'))
                journal_id = voucher.journal_id.id  # Assign the credit journal
            elif voucher.voucher_type == 'transfer_voucher':
                if not voucher.to_journal_id or not voucher.from_journal_id:
                    raise UserError(
                        _('Please ensure both the debit and credit accounts are set for Transfer Vouchers.'))
                journal_id = voucher.from_journal_id.id  # Assign the transfer journal

            # Validate that journal_id is set
            if not journal_id:
                raise UserError(_('The journal must be set before creating a journal entry.'))

            # Prepare common journal entry values
            move_vals = {
                'ref': voucher.name,
                'date': fields.Date.context_today(self),
                'journal_id': journal_id,  # Use the validated journal_id
                'line_ids': []
            }

            if voucher.voucher_type == 'debit_voucher':
                # For Debit Voucher: Debit the account, Credit bank/cash account
                move_vals['line_ids'] = [
                    # Debit entry for the specified account
                    (0, 0, {
                        'account_id': voucher.deb_account_id.id,
                        'name': _('Debit Voucher %s') % voucher.name,
                        'debit': voucher.amount,
                        'credit': 0.0,
                    }),
                    # Credit entry for the cash/bank account
                    (0, 0, {
                        'account_id': voucher.deb_payment_journal_id.default_account_id.id,  # Bank or cash account
                        'name': _('Debit Voucher %s') % voucher.name,
                        'debit': 0.0,
                        'credit': voucher.amount,
                    }),
                ]
            elif voucher.voucher_type == 'credit_voucher':
                # For Credit Voucher: Credit the account, Debit bank/cash account
                move_vals['line_ids'] = [
                    # Debit entry for the cash/bank account
                    (0, 0, {
                        'account_id': voucher.payment_journal_id.default_account_id.id,  # Bank or cash account
                        'name': _('Credit Voucher %s') % voucher.name,
                        'debit': voucher.amount,
                        'credit': 0.0,
                    }),
                    # Credit entry for the specified account
                    (0, 0, {
                        'account_id': voucher.account_id.id,
                        'name': _('Credit Voucher %s') % voucher.name,
                        'debit': 0.0,
                        'credit': voucher.amount,
                    }),
                ]
            elif voucher.voucher_type == 'transfer_voucher':
                # For Transfer Voucher: Debit one account, Credit another account
                move_vals['line_ids'] = [
                    # Debit entry for the transfer from account
                    (0, 0, {
                        'account_id': voucher.to_journal_id.default_account_id.id,  # From account
                        'name': _('Transfer Voucher %s') % voucher.name,
                        'debit': voucher.amount,
                        'credit': 0.0,
                    }),
                    # Credit entry for the transfer to account
                    (0, 0, {
                        'account_id': voucher.from_journal_id.default_account_id.id,  # To account
                        'name': _('Transfer Voucher %s') % voucher.name,
                        'debit': 0.0,
                        'credit': voucher.amount,
                    }),
                ]

            # Create the journal entry
            move = self.env['account.move'].create(move_vals)

            # Post the journal entry
            move.action_post()

            # Optionally update the voucher state to 'posted'
            voucher.state = 'posted'
            voucher.voucher_number = move.name  # Store journal entry reference if needed

# class VoucherEntry(models.Model):
#     _name = 'voucher.entry'
#     _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
#     _description = 'Voucher Entry on Brac'
#
#     VOUCHER_TYPES = [
#         ('debit_voucher', 'Debit Voucher'),
#         ('credit_voucher', 'Credit Voucher'),
#         ('transfer_voucher', 'Transfer Voucher')
#     ]
#
#     voucher_type = fields.Selection(VOUCHER_TYPES, string="Voucher Type", required=True)
#     name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
#     location = fields.Char(string="Location")
#     date = fields.Date(string="Date", default=fields.Date.context_today)
#     amount = fields.Float(string="Amount")
#     description = fields.Text(string="Description")
#
#     # Credit fields
#     account_id = fields.Many2one('account.account', string="Credit Account")
#     journal_id = fields.Many2one('account.journal', string="Credit Journal")
#     payment_journal_id = fields.Many2one('account.journal', string='Credit Payment Journal', required=False, store=True,
#                                          tracking=True)
#
#     # Debit fields
#     deb_account_id = fields.Many2one('account.account', string="Debit Account")
#     deb_journal_id = fields.Many2one('account.journal', string="Debit Journal")
#     deb_payment_journal_id = fields.Many2one('account.journal', string='Debit Payment Journal', required=False,
#                                              store=True,
#                                              tracking=True)
#
#     voucher_number = fields.Char(string="Voucher Number", readonly=True)
#
#     state = fields.Selection([
#         ('draft', 'Draft'),
#         ('confirm', 'Confirm'),
#         ('posted', 'Posted')
#     ], default='draft', string="Status")
#
#     # Helper boolean fields to manage field visibility and required status
#     show_debit_fields = fields.Boolean(compute='_compute_show_fields', store=False)
#     show_credit_fields = fields.Boolean(compute='_compute_show_fields', store=False)
#
#     @api.depends('voucher_type')
#     def _compute_show_fields(self):
#         """Dynamically show/hide fields based on voucher type."""
#         for record in self:
#             if record.voucher_type == 'debit_voucher':
#                 record.show_debit_fields = True
#                 record.show_credit_fields = False
#             elif record.voucher_type == 'credit_voucher':
#                 record.show_debit_fields = False
#                 record.show_credit_fields = True
#             else:  # Transfer voucher
#                 record.show_debit_fields = False
#                 record.show_credit_fields = False
#
#     @api.onchange('voucher_type')
#     def _onchange_voucher_type(self):
#         """Make fields mandatory or optional based on the voucher type."""
#         if self.voucher_type == 'debit_voucher':
#             self.deb_account_id = False
#             self.deb_journal_id = False
#             self.deb_payment_journal_id = False
#         elif self.voucher_type == 'credit_voucher':
#             self.account_id = False
#             self.journal_id = False
#             self.payment_journal_id = False
#
#     @api.model
#     def create(self, vals):
#         """Override the create method to assign a sequence number dynamically based on voucher type."""
#         if vals.get('name', '/') == '/':
#             # Generate the sequence number based on the voucher type
#             if vals['voucher_type'] == 'debit_voucher':
#                 sequence_code = 'debit.voucher'
#             elif vals['voucher_type'] == 'credit_voucher':
#                 sequence_code = 'credit.voucher'
#             else:
#                 sequence_code = 'transfer.voucher'
#
#             # Generate the sequence number from the appropriate sequence code
#             new_seq = self.env['ir.sequence'].next_by_code(sequence_code) or '/'
#             # Format the sequence with custom logic, e.g., adding the current year
#             custom_string = f'{vals["voucher_type"].replace("_", " ").title()}-'
#             vals['name'] = f'{custom_string}{new_seq}'
#
#         return super(VoucherEntry, self).create(vals)
#
#     def action_create_journal_entry(self):
#         for voucher in self:
#             # Check if the amount and necessary fields are filled
#             if not voucher.amount or not voucher.deb_account_id or not voucher.deb_journal_id:
#                 raise UserError(_(
#                     'Please ensure that all fields including Amount, Account, and Journal are set before creating a journal entry.'))
#
#             # Prepare common journal entry values
#             move_vals = {
#                 'ref': voucher.name,
#                 'date': fields.Date.context_today(self),
#                 'journal_id': voucher.journal_id.id,
#                 'line_ids': []
#             }
#
#             if voucher.voucher_type == 'debit_voucher':
#                 move_vals['line_ids'] = [
#                     (0, 0, {
#                         'account_id': voucher.deb_account_id.id,
#                         'name': _('Debit Voucher %s') % voucher.name,
#                         'debit': voucher.amount,
#                         'credit': 0.0,
#                     }),
#                     (0, 0, {
#                         'account_id': voucher.deb_payment_journal_id.default_account_id.id,
#                         'name': _('Debit Voucher %s') % voucher.name,
#                         'debit': 0.0,
#                         'credit': voucher.amount,
#                     }),
#                 ]
#             elif voucher.voucher_type == 'credit_voucher':
#                 move_vals['line_ids'] = [
#                     (0, 0, {
#                         'account_id': voucher.payment_journal_id.default_account_id.id,
#                         'name': _('Credit Voucher %s') % voucher.name,
#                         'debit': voucher.amount,
#                         'credit': 0.0,
#                     }),
#                     (0, 0, {
#                         'account_id': voucher.account_id.id,
#                         'name': _('Credit Voucher %s') % voucher.name,
#                         'debit': 0.0,
#                         'credit': voucher.amount,
#                     }),
#                 ]
#             elif voucher.voucher_type == 'transfer_voucher':
#                 move_vals['line_ids'] = [
#                     (0, 0, {
#                         'account_id': voucher.account_id.id,
#                         'name': _('Transfer Voucher %s') % voucher.name,
#                         'debit': voucher.amount,
#                         'credit': 0.0,
#                     }),
#                     (0, 0, {
#                         'account_id': voucher.journal_id.default_account_id.id,
#                         'name': _('Transfer Voucher %s') % voucher.name,
#                         'debit': 0.0,
#                         'credit': voucher.amount,
#                     }),
#                 ]
#
#             move = self.env['account.move'].create(move_vals)
#             move.action_post()
#             voucher.state = 'posted'
#             voucher.voucher_number = move.name
#
    def action_post(self):
        for voucher in self:
            if voucher.state != 'draft':
                raise UserError(_('Only draft vouchers can be posted.'))
            voucher.action_create_journal_entry()
            voucher.state = 'posted'

    def action_draft(self):
        for voucher in self:
            if voucher.state != 'posted':
                raise UserError(_('Only posted vouchers can be reset to draft.'))
            voucher.state = 'draft'
