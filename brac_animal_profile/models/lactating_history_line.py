from odoo import api, fields, models


class LactatingHistoryLine(models.Model):
    _name = 'lactating.history.line'
    _description = 'Lactating History'

    name = fields.Integer(string='Lactation No.', copy=False, help='Lactating Number')
    date_start = fields.Date(string='Lactation Start Date', help='Start Date of Lactating')
    date_end = fields.Date(string='Lactation End Date', help='End Date of Lactating')
    animal_id = fields.Many2one('animal.profile', string="Animal ID", readonly=True)
