from odoo import fields, models, api, _
from odoo.exceptions import UserError


class ChequePrintConfig(models.Model):
    _name = 'cheque.print.config'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Cheque print config'

    name = fields.Char(required=True, tracking=True)
    journal_ids = fields.One2many('account.journal', 'cheque_print_config_id', string='Bank')

    page_width = fields.Float(required=True, tracking=True)
    page_height = fields.Float(required=True, tracking=True)
    cheque_type_top = fields.Float(required=True, tracking=True)
    cheque_type_left = fields.Float(required=True, tracking=True)
    date_top = fields.Float(required=True, tracking=True)
    date_left = fields.Float(required=True, tracking=True)
    date_gap = fields.Float(required=True, tracking=True)
    pay_to_top = fields.Float(required=True, tracking=True)
    pay_to_left = fields.Float(required=True, tracking=True)
    amount_in_words_top = fields.Float(required=True, tracking=True)
    amount_in_words_left = fields.Float(required=True, tracking=True)
    amount_top = fields.Float(required=True, tracking=True)
    amount_left = fields.Float(required=True, tracking=True)


class AccountJournal(models.Model):
    _inherit = 'account.journal'

    cheque_print_config_id = fields.Many2one('cheque.print.config', string='Cheque Print Configuration')