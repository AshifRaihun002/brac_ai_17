# -*- coding: utf-8 -*-

# from odoo import models, fields, api


# class aisp_profile(models.Model):
#     _name = 'aisp_profile.aisp_profile'
#     _description = 'aisp_profile.aisp_profile'

#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100

