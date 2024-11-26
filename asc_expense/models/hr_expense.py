from odoo import models, fields, api,_

class Expense(models.Model):
    _inherit = 'hr.expense'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center')
    asm_id = fields.Many2one('hr.employee', string='ASM', related='asc_id.asm_id')
    payment_mode = fields.Selection(default='company_account')