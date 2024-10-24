from odoo import api, fields, models


class AnimalProfile(models.Model):
    _inherit = 'animal.profile'

    lifetime_semen_production = fields.Float(string='Lifetime Semen Production (Doses)',
                                             compute='_compute_lifetime_semen_count')

    def _compute_lifetime_semen_count(self):
        for record in self:
            count = sum(self.env['mrp.production'].sudo().search(
                [('animal_id', '=', record.name), ('state', '=', 'done')]).mapped('product_qty'))
            if count:
                record.lifetime_semen_production = count
            else:
                record.lifetime_semen_production = 0
