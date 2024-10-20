# -*- coding: utf-8 -*-

# from odoo import models, fields, api


# class brac_stock_validate(models.Model):
#     _name = 'brac_stock_validate.brac_stock_validate'
#     _description = 'brac_stock_validate.brac_stock_validate'

#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100

