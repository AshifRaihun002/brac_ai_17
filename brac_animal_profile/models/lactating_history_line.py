from odoo import api, fields, models
from datetime import timedelta


class LactatingHistoryLine(models.Model):
    _name = 'lactating.history.line'
    _description = 'Lactating History'

    name = fields.Integer(string='Lactation No.', copy=False, help='Lactating Number')
    date_start = fields.Date(string='Lactation Start Date', help='Start Date of Lactating')
    date_end = fields.Date(string='Lactation End Date', help='End Date of Lactating')
    day_count = fields.Float(string='Lactation Day Count', compute='_compute_day_count')
    animal_id = fields.Many2one('animal.profile', string="Animal ID", readonly=True)

    @api.depends('date_start', 'date_end')
    def _compute_day_count(self):
        for record in self:
            if record.date_start:
                # If date_end is given, calculate the difference between date_start and date_end
                if record.date_end:
                    delta = record.date_end - record.date_start
                    record.day_count = delta.days
                else:
                    # If date_end is not given, calculate the difference between date_start and today
                    delta = fields.Date.context_today(self) - record.date_start
                    record.day_count = delta.days
            else:
                # If date_start is not provided, set day_count to 0
                record.day_count = 0

