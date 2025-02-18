from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    bull_station_id = fields.Many2one('bull.station', string='Bull Station')