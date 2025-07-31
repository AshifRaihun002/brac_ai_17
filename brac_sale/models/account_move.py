from odoo import models, fields, api, _
from datetime import timedelta

from odoo.exceptions import ValidationError


class InheritAccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    is_bullstation_sale = fields.Boolean(string='Is a Bullstation sale Line', default=False)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')


class InheritAccountMove(models.Model):
    _inherit = 'account.move'
    is_bullstation_sale = fields.Boolean(string='Is a Bullstation sale Line', default=False)


