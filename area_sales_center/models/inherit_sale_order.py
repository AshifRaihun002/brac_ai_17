from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', help="Area Sales Center")

    # @api.onchange('aisp_id')
    # def _onchange_aisp_id(self):
    #     if self.aisp_id:
    #         self.asc_id = self.aisp_id.asc_id
