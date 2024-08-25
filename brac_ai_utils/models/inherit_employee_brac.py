# -*- coding: utf-8 -*-

from odoo import models, fields, api


class BracEmployee(models.Model):
    _inherit = 'hr.employee'
    _description = 'Employee'

    roadmap_id = fields.Many2one('misl.roadmap', string='Roadmap', required=True)
#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100

