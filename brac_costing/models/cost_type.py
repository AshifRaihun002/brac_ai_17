from odoo import api, fields, models, _


class CostType(models.Model):
    _name = 'cost.type'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Cost Type'
    _rec_names_search = ['name', 'code']
    _order = 'sequence'

    sequence = fields.Integer(string="Sequence", help="Used to order stages")
    name = fields.Char(string="Name", required=True, help="Name of the Cost Type", tracking=True)
    code = fields.Char(string="Code", required=True, help="Code of the Cost Type", tracking=True)
    cost_type_line_ids = fields.One2many('cost.type.line', 'cost_type_id', string="Cost Type Line")


class CostTypeLine(models.Model):
    _name = 'cost.type.line'
    _description = 'Cost Type Line'

    cost_type_id = fields.Many2one('cost.type', string='Cost Type')
    product_id = fields.Many2one('product.product', string='Finished Product')
    account_ids = fields.Many2many('account.account', string='Account')
    cost_product_ids = fields.Many2many('product.product', string='Cost Product')


class AccountAccount(models.Model):
    _inherit = 'account.account'

    cost_type_id = fields.Many2one('cost.type', string='Cost Type')
