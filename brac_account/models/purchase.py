from odoo import models, fields, api, _


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    bull_station_id = fields.Many2one('bull.station', string='Bull Station')

    analytic_account_id = fields.Many2one('account.analytic.account', related='bull_station_id.analytic_account_id')


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    def _prepare_account_move_line(self, move=False):
        result = super()._prepare_account_move_line(move=move)

        result['analytic_distribution'] = {self.order_id.analytic_account_id.id: 100}

        return result
