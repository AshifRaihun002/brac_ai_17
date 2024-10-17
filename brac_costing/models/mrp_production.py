# -*- coding: utf-8 -*-


from odoo import fields, models,api



class MrpProductionCosting(models.Model):
    _inherit = 'mrp.production'

    def button_mark_done(self):
        res = super(MrpProductionCosting, self).button_mark_done()

        cost_lines = []
        for line in self.bom_id.cost_lines:
            cost_lines.append((0, 0, {
                'name': line.name or 'equal split',
                'split_method': line.split_method or 'equal',
                'price_unit': line.price_unit * self.product_qty or 5.0,
                'account_id': line.account_id.id,
                'product_id': line.product_id.id
            }))

        landed_cost =self.env["stock.landed.cost"].create({
            'target_model' : 'manufacturing',
            'mrp_production_ids': self.ids,
            'cost_lines': cost_lines,
        })
        landed_cost.button_validate()

        return res
