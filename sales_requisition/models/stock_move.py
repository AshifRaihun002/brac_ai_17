from odoo import models, fields, api, _
from odoo.exceptions import UserError


class StockMove(models.Model):
    _inherit = 'stock.move'

    evaporation_loss_id = fields.Many2one('evaporation.loss', string='Evaporation Loss')
    material_consumption_id = fields.Many2one('material.consumption', string='Material Consumption')

    def unlink(self):
        if self.picking_id and self.picking_id.transfer_id and not self.picking_id.sales_requisition_id and not self.name.startswith('New Move:'):
            raise UserError(_("Can not delete lines for a distribution transfer"))

        return super().unlink()

    # def _generate_valuation_lines_data(self, partner_id, qty, debit_value, credit_value, debit_account_id, credit_account_id, svl_id, description):
    #     result = super()._generate_valuation_lines_data(partner_id, qty, debit_value, credit_value, debit_account_id, credit_account_id, svl_id, description)
    #
    #     # For evaporation loss
    #     if self.evaporation_loss_id:
    #         warehouse = self.evaporation_loss_id.asc_warehouse_id or self.evaporation_loss_id.warehouse_id
    #         analytic_account = warehouse.analytic_account_id if warehouse.analytic_account_id else None
    #
    #         if analytic_account:  # Add analytic distribution only if it exists
    #             for line in result:
    #                 result[line]['analytic_distribution'] = {analytic_account.id: 100}
    #
    #     # For material consumption
    #     if self.material_consumption_id:
    #         warehouse = self.material_consumption_id.warehouse_id
    #         analytic_account = warehouse.analytic_account_id if warehouse.analytic_account_id else None
    #
    #         if analytic_account:  # Add analytic distribution only if it exists
    #             for line in result:
    #                 result[line]['analytic_distribution'] = {analytic_account.id: 100}
    #
    #     return result