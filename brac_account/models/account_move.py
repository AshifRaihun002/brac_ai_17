from odoo import models, fields, api, _
from odoo.tools import frozendict, format_date, float_compare, Query
from odoo.exceptions import UserError

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    # def _get_default_analytic_distribution(self):
    #     return {self.env.company_id.analytic_account_id.id: 100} if self.env.company_id.analytic_account_id else {}

    # analytic_distribution = fields.Json(
    #     default="_get_default_analytic_distribution",
    # )

    @api.depends('account_id', 'partner_id', 'product_id')
    def _compute_analytic_distribution(self):
        cache = {}
        for line in self:
            # if line.display_type == 'product' or not line.move_id.is_invoice(include_receipts=True):
            arguments = frozendict({
                "product_id": line.product_id.id,
                "product_categ_id": line.product_id.categ_id.id,
                "partner_id": line.partner_id.id,
                "partner_category_id": line.partner_id.category_id.ids,
                "account_prefix": line.account_id.code,
                "company_id": line.company_id.id,
            })
            if arguments not in cache:
                if line.move_id.move_type == 'in_invoice' and line.move_id.bill_bull_station_id and line.move_id.bill_bull_station_id.analytic_account_id:
                    cache[arguments] = {str(line.move_id.bill_bull_station_id.analytic_account_id.id): 100}
                elif line.move_id.move_type == 'entry' and line.payment_id and line.payment_id.bull_station_id and line.payment_id.bull_station_id.analytic_account_id:
                    cache[arguments] = {str(line.payment_id.bull_station_id.analytic_account_id.id): 100}
                elif  line.move_id.move_type == 'out_invoice' and line.move_id.bill_bull_station_id and line.move_id.bill_bull_station_id.analytic_account_id:
                    cache[arguments] = {str(line.move_id.bill_bull_station_id.analytic_account_id.id): 100}
                else:
                    cache[arguments] = self.env['account.analytic.distribution.model']._get_distribution(arguments)
            line.analytic_distribution = cache[arguments] or line.analytic_distribution


class AccountMove(models.Model):
    _inherit = 'account.move'

    bill_bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    purchase_journal_entry_id = fields.Many2one('account.move', string='Purchase Journal Entry')

    def action_post(self):
        for move in self:
            accounting_date = move.date
            lock_date = self.env.company.period_lock_date
            all_users_lock_date = self.env.company.fiscalyear_lock_date
            if lock_date:
                if accounting_date < lock_date and not self.env.user.has_group('account.group_account_manager'):
                    raise UserError(_("You cannot post a journal entry before the accounting lock date! Please contact with Administrator!"))

            # if all_users_lock_date:
            #     if accounting_date > all_users_lock_date:
            #         raise UserError(_("You cannot post a journal entry after the accounting lock date!"))

        res = super().action_post()
        # for move in self:
        #     if move.move_type == 'in_invoice':
        #         if not move.purchase_journal_entry_id:
        #             po_related_line = move.invoice_line_ids.filtered(
        #                 lambda l: (
        #                         (l.purchase_line_id or l.purchase_order_id)
        #                         and l.product_id
        #                         and l.product_id.detailed_type == "product"
        #                         and l.product_id.categ_id.property_valuation == "real_time"
        #                         and l.product_id.categ_id.property_cost_method == "average"
        #                 )
        #             )
        #             if po_related_line:
        #                 partner = move.partner_id
        #                 if not partner.property_account_payable_id:
        #                     raise UserError(
        #                         _("Vendor %s does not have a payable account configured.") % partner.display_name)
        #
        #                 move_lines_vals = []
        #                 total_amount = 0.0
        #
        #                 for line in po_related_line:
        #                     accounts_data = line.product_id.product_tmpl_id.get_product_accounts()
        #                     stock_input_acc = accounts_data.get('stock_input')
        #                     if not stock_input_acc:
        #                         raise UserError(
        #                             _("No stock incoming account defined on product %s") % line.product_id.display_name)
        #
        #                     line_amount = line.price_subtotal or line.debit or line.credit
        #                     total_amount += line_amount
        #
        #                     move_lines_vals.append((0, 0, {
        #                         'name': _('Stock Incoming for %s') % line.product_id.display_name,
        #                         'account_id': stock_input_acc.id,
        #                         'credit': line_amount,
        #                         'debit': 0.0,
        #                         'partner_id': partner.id,
        #                         'product_id': line.product_id.id,
        #                     }))
        #
        #                 move_lines_vals.append((0, 0, {
        #                     'name': _('Vendor Payable'),
        #                     'account_id': partner.property_account_payable_id.id,
        #                     'debit': total_amount,
        #                     'credit': 0.0,
        #                     'partner_id': partner.id,
        #                 }))
        #
        #                 journal = move.journal_id
        #                 if not journal:
        #                     raise UserError(_("No journal found for the Bill %s") % move.name)
        #
        #                 extra_move = self.env['account.move'].sudo().create({
        #                     'journal_id': journal.id,
        #                     'date': move.date,
        #                     'ref': _('Extra Journal Entry for %s') % move.name,
        #                     'line_ids': move_lines_vals,
        #                 })
        #
        #                 move.purchase_journal_entry_id = extra_move.id
        #                 extra_move.sudo().action_post()
        #
        #         if move.purchase_journal_entry_id and move.purchase_journal_entry_id.state == 'draft':
        #             move.purchase_journal_entry_id.sudo().action_post()

        return res

    # def button_draft(self):
    #     res = super().button_draft()
    #     for move in self:
    #         if move.purchase_journal_entry_id:
    #             move.purchase_journal_entry_id.sudo().button_draft()
    #             move.purchase_journal_entry_id.sudo().unlink()
    #             move.purchase_journal_entry_id = False
    #     return res


    def action_register_payment(self):
        result = super().action_register_payment()

        result['context']['default_bull_station_id'] = self.bill_bull_station_id.id if self.bill_bull_station_id else False

        return result
    def js_remove_outstanding_partial(self,partial_id):
        if not self.env.user.has_group('brac_account.group_accounting_unreconcile_access'):
            raise UserError(_('You are not allowed to undo reconciliation.'))
        result = super().js_remove_outstanding_partial(partial_id)
        return result

    # @api.model
    # def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
    #     res = super(AccountMove, self).fields_view_get(view_id=view_id, view_type=view_type, toolbar=toolbar,
    #                                                     submenu=submenu)
    #     # Add your condition here
    #     if view_type == 'form' and not self.move_type == 'entry':  # Example condition
    #         res['arch'] = res['arch'].replace('create="true"', 'create="false"')
    #     return res

