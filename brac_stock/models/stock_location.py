from odoo import api, fields, models


class StockLocation(models.Model):
    _inherit = 'stock.location'

    is_lab_location = fields.Boolean(string='Is Lab Location', default=False)
    is_dispatch_location = fields.Boolean(string='Is Dispatch Location', default=False)
    is_da_location = fields.Boolean(string='Is DA Location', default=False)
    is_damage_location = fields.Boolean(string='Is Damage Location', default=False)
    is_gene_bank_location = fields.Boolean(string='Is Gene Bank', default=False)
    is_asc_location = fields.Boolean(string='Is ASC Location', default=False)
    is_ln2_adjustment_location = fields.Boolean(string='Is LN2 Adjustment Location', default=False)
    is_vie_location = fields.Boolean(string='Is VIE Location', default=False)
    is_semen_adjustment_location = fields.Boolean(string='Is Semen Adjustment Location', default=False)


class StockWarehouse(models.Model):
    _inherit = 'stock.warehouse'

    code = fields.Char(size=30)


