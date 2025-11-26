from odoo import models, fields, api, _
from odoo.exceptions import UserError


class CostingProductWizard(models.TransientModel):
    _name = 'costing.product.wizard'
    _description = 'Costing Product Wizard'

    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    # analytic_account_id = fields.Many2one('account.analytic.account', string='Analytic Account')
    product_ids = fields.Many2many('product.product', string='Select Products')
    # wizard_line_ids = fields.One2many('costing.product.wizard.line', 'wizard_id', string='Wizard Line')
    # product_domain_ids = fields.Many2many('product.product')

    @api.model
    def default_get(self, fields):
        res = super(CostingProductWizard, self).default_get(fields)
        costing_sheet = self.env[self.env.context.get('active_model')].sudo().browse(self.env.context.get('active_id'))
        res['bull_station_id'] = costing_sheet.bull_station_id.id
        return res

    # @api.depends('analytic_account_id')
    # def _compute_product_domain_ids(self):
    #     for rec in self:
    #         if rec.analytic_account_id:
    #             analytic_distribution = self.env['account.analytic.distribution.model'].sudo().search([('analytic_distribution', '=', rec.analytic_account_id.name)])
    #             products = []
    #             for analytic in analytic_distribution:
    #                 products.append(analytic.product_id.id)
    #             rec.product_domain_ids = products

    def button_confirm(self):
        for record in self:
            if not record.product_ids:
                raise UserError(_('Please select at least one product!'))

            costing_sheet = self.env[self.env.context.get('active_model')].sudo().browse(
                self.env.context.get('active_id'))

            costing_sheet.costing_line_ids.unlink()
            costing_sheet.costing_sheet_inventory_line_ids.unlink()

            costing_lines = [(0, 0, {
                'product_id': product.id,
                'depreciation_on_bull': 0.0,
            }) for product in record.product_ids]

            inventory_lines = [(0, 0, {
                'product_id': product.id,
            }) for product in record.product_ids]

            costing_sheet.sudo().write({
                'costing_line_ids': costing_lines,
                'costing_sheet_inventory_line_ids': inventory_lines,
            })


class CostingProductWizardLine(models.TransientModel):
    _name = 'costing.product.wizard.line'
    _description = 'Costing Product Wizard Line'

    product_id = fields.Many2one('product.product', string='Product')
    depreciation_on_bull = fields.Float(string='Depreciation on Bull')
    wizard_id = fields.Many2one('costing.product.wizard', string='Wizard')


