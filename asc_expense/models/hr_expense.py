from odoo import models, fields, api,_

class Expense(models.Model):
    _inherit = 'hr.expense'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center')
    asm_id = fields.Many2one('hr.employee', string='ASM', related='asc_id.asm_id')
    payment_mode = fields.Selection(default='company_account')


class ExpenseSheet(models.Model):
    _inherit = 'hr.expense.sheet'

    # def action_approve_expense_sheets(self):
    #     for rec in self:
    #         res = super().action_approve_expense_sheets()
    #         if res:
    #             return res
    #         # rec.action_sheet_move_create()
    #         return res
    def _do_approve(self):
        res = super()._do_approve()
        self.action_sheet_move_create()
        return res
