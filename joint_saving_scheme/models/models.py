# -*- coding: utf-8 -*-

# from odoo import models, fields, api


# class joint_saving_scheme(models.Model):
#     _name = 'joint_saving_scheme.joint_saving_scheme'
#     _description = 'joint_saving_scheme.joint_saving_scheme'

#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100

