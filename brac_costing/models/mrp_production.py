# -*- coding: utf-8 -*-


from odoo import fields, models,api



class MrpProductionCosting(models.Model):
    _inherit = 'mrp.production'

    landed_cost_id = fields.Many2one('stock.landed.cost', string='Landed Costs')

    def button_mark_done(self):
        res = super(MrpProductionCosting, self).button_mark_done()

        cost_lines = []
        for line in self.bom_id.cost_lines:
            cost_lines.append((0, 0, {
                'name': line.name or 'BY Quantity',
                'split_method': line.split_method or 'by_quantity',
                'price_unit': line.price_unit * self.product_qty or 5.0,
                'account_id': line.account_id.id,
                'product_id': line.product_id.id,
                'analytic_distribution': self.analytic_distribution,
            }))

        landed_cost =self.env["stock.landed.cost"].sudo().create({
            'target_model' : 'manufacturing',
            'mrp_production_ids': self.ids,
            'cost_lines': cost_lines,
        })
        self.sudo().landed_cost_id =landed_cost.id
        landed_cost.sudo().button_validate()

        return res

    def action_view_landed_cost(self):
        action = self.env["ir.actions.actions"]._for_xml_id("stock_landed_costs.action_stock_landed_cost")
        if action:
            action['domain'] = [('id', '=', self.landed_cost_id.id)]
            action['context'] = dict(self._context, create=False)
            return action
