from odoo import models, fields, api, _


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    property_account_income_id = fields.Many2one('account.account', domain=['&', ('deprecated', '=', False), ('account_type', 'not in', ('asset_cash','liability_credit_card','off_balance'))])