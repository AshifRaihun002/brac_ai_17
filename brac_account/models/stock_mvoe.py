from odoo import models, fields, api, _
from odoo.tools import frozendict, format_date, float_compare, Query
from odoo.exceptions import UserError


class StockMove(models.Model):
    _inherit = 'stock.move'

    def _generate_valuation_lines_data(self, partner_id, qty, debit_value, credit_value, debit_account_id, credit_account_id, svl_id, description):
        result = super()._generate_valuation_lines_data(partner_id, qty, debit_value, credit_value, debit_account_id, credit_account_id, svl_id, description)

        distribution_model = self.env['account.analytic.distribution.model'].search([('product_id', '=', self.product_id.id)])

        if distribution_model:
            for line in result:
                result[line]['analytic_distribution'] = distribution_model[0].analytic_distribution

        else:

            if self.purchase_line_id and self._is_out() and self._is_returned(valued_type='out') and self.location_id.warehouse_id.analytic_account_id:
                for line in result:
                    result[line]['analytic_distribution'] = {self.location_id.warehouse_id.analytic_account_id.id: 100}

            elif self.purchase_line_id and self._is_in() and self.location_dest_id.warehouse_id.analytic_account_id:
                for line in result:
                    result[line]['analytic_distribution'] = {self.location_dest_id.warehouse_id.analytic_account_id.id: 100}

            elif self.raw_material_production_id:
                for line in result:
                    result[line]['analytic_distribution'] = self.raw_material_production_id.analytic_distribution

            elif self.production_id:
                for line in result:
                    result[line]['analytic_distribution'] = self.production_id.analytic_distribution

            elif self.unbuild_id:
                for line in result:
                    result[line]['analytic_distribution'] = self.unbuild_id.mo_id.analytic_distribution

            # elif self.feed_delivery_id:
            #     for line in result:
            #         result[line]['analytic_distribution'] =  {self.feed_delivery_id.bull_station_id.analytic_account_id.id: 100}

            else:
                if self._is_in() and self.location_dest_id.warehouse_id.analytic_account_id:
                    for line in result:
                        result[line]['analytic_distribution'] = {self.location_dest_id.warehouse_id.analytic_account_id.id: 100}
                elif self._is_out() and self.location_id.warehouse_id.analytic_account_id:
                    for line in result:
                        result[line]['analytic_distribution'] = {self.location_id.warehouse_id.analytic_account_id.id: 100}

        return result

    # def _get_src_account(self, accounts_data):
    #     """ Returns the payable account of the vendor if the move is a purchase move --> Farhan """
    #     self.ensure_one()
    #     if self.purchase_line_id and self.product_id.detailed_type == "product" and self.product_id.categ_id.property_valuation == "real_time" and self.product_id.categ_id.property_cost_method == "average":
    #         if not self.purchase_line_id.partner_id or not self.purchase_line_id.partner_id.property_account_payable_id:
    #             raise UserError(_("Vendor doesn't have a payable account configured. Please configure a payable account for the vendor '%s'.") % self.partner_id.name)
    #         return self.purchase_line_id.partner_id.property_account_payable_id.id
    #
    #     return super()._get_src_account(accounts_data)
