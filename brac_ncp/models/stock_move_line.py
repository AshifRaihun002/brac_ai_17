from odoo import api, fields, models


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    is_ncp_move = fields.Boolean(string='Is NCP?', default=False, readonly=True)

class StockMove(models.Model):
    _inherit = 'stock.move'

    raw_material_adjustment_line_id = fields.Many2one('raw.material.adjustment.line', string="Raw Material Adjustment Line")
    ncp_id = fields.Many2one('ncp.ncp', string="NCP")


    def _generate_valuation_lines_data(self, partner_id, qty, debit_value, credit_value, debit_account_id, credit_account_id, svl_id, description):
        result = super()._generate_valuation_lines_data(partner_id, qty, debit_value, credit_value, debit_account_id, credit_account_id, svl_id, description)

        if self.ncp_id:
            warehouse = self.ncp_id.location_id.warehouse_id

            analytic_account = warehouse.analytic_account_id
            for line in result:
                result[line]['analytic_distribution'] =  {analytic_account.id: 100} if analytic_account else {}

        if self.raw_material_adjustment_line_id:
            analytic_account = self.raw_material_adjustment_line_id.location_id.warehouse_id.analytic_account_id
            for line in result:
                result[line]['analytic_distribution'] =  {analytic_account.id: 100} if analytic_account else {}

        return result
