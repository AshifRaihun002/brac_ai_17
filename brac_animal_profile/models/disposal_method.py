from odoo import fields, models, api


class DisposalMethod(models.Model):
    _name = "disposal.method"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Disposal Methods"

    name = fields.Char(string="Name", required=True, help="Name of the Disposal Methods", tracking=True)
    sequence = fields.Integer(string="Sequence", help="Used to order stages")
