from odoo import fields, models, api


class AnimalSpecies(models.Model):
    _name = "animal.species"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Animal Species"

    name = fields.Char(string="Name", required=True, help="Name of the Species", tracking=True)
    sequence = fields.Integer(string="Sequence", help="Used to order stages")
