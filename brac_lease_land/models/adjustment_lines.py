from odoo import api, fields, models, _


class AdjustmentLines(models.Model):
    _name = 'adjustment.line'
    _description = 'Advance Lines'

    name = fields.Char(string='Ref', readonly=True)
    date = fields.Date(string="Date", required=True, help="Date of the Adjustment")
    amount = fields.Float(string="Amount", help="Amount of the Adjustment")
    status = fields.Selection([('due', 'Due'), ('paid', 'Paid')])
    adjustment_id = fields.Many2one('advance.third.party', string="Adjustment")
