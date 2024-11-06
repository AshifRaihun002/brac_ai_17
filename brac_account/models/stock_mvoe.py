from odoo import models, fields, api, _


class StockMove(models.Model):
    _inherit = 'stock.move'

    def _generate_valuation_lines_data(self, partner_id, qty, debit_value, credit_value, debit_account_id, credit_account_id, svl_id, description):
        result = super()._generate_valuation_lines_data(partner_id, qty, debit_value, credit_value, debit_account_id, credit_account_id, svl_id, description)
        if self.purchase_line_id and self.purchase_line_id.order_id.analytic_account_id:
            for line in result:
                result[line]['analytic_distribution'] = {self.purchase_line_id.order_id.analytic_account_id.id: 100}

        return result

