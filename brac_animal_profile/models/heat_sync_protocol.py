from odoo import fields, models, api


class HeatSyncProtocol(models.Model):
    _name = "heat.sync.protocol"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Heat Sync Protocol"

    name = fields.Char(string="Name", required=True, help="Name of the Heat Sync Protocol", tracking=True)
    sequence = fields.Integer(string="Sequence", help="Used to order stages")
