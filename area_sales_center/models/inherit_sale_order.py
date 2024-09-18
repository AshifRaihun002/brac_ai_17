from odoo import models, fields, api


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', help="Area Sales Center")

    @api.onchange('partner_id')
    def _compute_asc(self):
        if self.partner_id.is_aisp:
            self.asc_id = self.partner_id.asc_id

    @api.onchange('asc_id')
    def _onchange_asc_id(self):
        if self.asc_id:
            self.warehouse_id = self.asc_id.warehouse_id
