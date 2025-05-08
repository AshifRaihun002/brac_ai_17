from odoo import fields, models, api


class ModelName(models.Model):
    _name = 'jss.payment'
    _description = 'Joint Saving Scheme payment'

    aisp_id = fields.Many2one('res.partner', string="AISP ID", tracking=True)
    opening_jss_amount = fields.Float(string='Opening JSS Amount',related='aisp_id.opening_jss_amount', tracking=True)
