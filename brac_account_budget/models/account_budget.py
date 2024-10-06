# -*- coding: utf-8 -*-

from odoo import models, fields, api,_
from odoo.exceptions import ValidationError


class BracAccountBudget(models.Model):
    _inherit = 'crossovered.budget.lines'

    account_id = fields.Many2one('account.account', "Account",
                                   # check_company=True,
                                   domain="[('deprecated', '=', False)]")

    @api.constrains('general_budget_id', 'analytic_account_id','account_id')
    def _must_have_analytical_or_budgetary_or_both(self):
        for record in self:
            if not record.analytic_account_id and not record.general_budget_id and not record.account_id:
                raise ValidationError(
                    _("You have to enter at least a budgetary position or analytic account or account on a budget line."))



    def _compute_practical_amount(self):
        # super()._compute_practical_amount()
        for line in self:
            acc_ids = line.account_id.ids
            date_to = line.date_to
            date_from = line.date_from
            if line.analytic_account_id.id:
                analytic_line_obj = self.env['account.analytic.line']
                domain = [('account_id', '=', line.analytic_account_id.id),
                          ('date', '>=', date_from),
                          ('date', '<=', date_to),
                          ]
                if acc_ids:
                    domain += [('general_account_id', 'in', acc_ids)]

                where_query = analytic_line_obj._where_calc(domain)
                analytic_line_obj._apply_ir_rules(where_query, 'read')
                from_clause, where_clause, where_clause_params = where_query.get_sql()
                select = "SELECT SUM(amount) from " + from_clause + " where " + where_clause

            else:
                aml_obj = self.env['account.move.line']
                domain = [('account_id', 'in',
                           line.account_id.ids),
                          ('date', '>=', date_from),
                          ('date', '<=', date_to),
                          ('parent_state', '=', 'posted')
                          ]
                where_query = aml_obj._where_calc(domain)
                aml_obj._apply_ir_rules(where_query, 'read')
                from_clause, where_clause, where_clause_params = where_query.get_sql()
                select = "SELECT sum(credit)-sum(debit) from " + from_clause + " where " + where_clause

            self.env.cr.execute(select, where_clause_params)
            line.practical_amount = self.env.cr.fetchone()[0] or 0.0
