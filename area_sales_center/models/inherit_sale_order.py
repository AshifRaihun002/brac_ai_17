from odoo import models, fields, api


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', help="Area Sales Center")
    region_id = fields.Many2one('misl.region', string='Region', related='asc_id.region_id', store=True)
    zone_id = fields.Many2one('misl.zone', string='Zone',related='region_id.zone_id', store=True)

    @api.onchange('partner_id')
    def _compute_asc(self):
        for rec in self:
            if rec.partner_id.is_aisp:
                rec.asc_id = rec.partner_id.asc_id

    @api.onchange('asc_id')
    def _onchange_asc_id(self):
        for rec in self:
            if rec.asc_id:
                rec.warehouse_id = rec.asc_id.warehouse_id


class SaleReportInherit(models.Model):
    _inherit = 'sale.report'

    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', help="Area Sales Center",
                             readonly=True)
    region_id = fields.Many2one('misl.region', string='Region', readonly=True)
    zone_id = fields.Many2one('misl.zone', string='Zone', readonly=True)

    def _select_additional_fields(self):
        res = super()._select_additional_fields()
        res['asc_id'] = "s.asc_id"
        res['region_id'] = "s.region_id"
        res['zone_id'] = "s.zone_id"
        return res

    def _group_by_sale(self):
        res = super()._group_by_sale()
        res += """,
            s.asc_id,
            s.region_id,
            s.zone_id"""
        return res