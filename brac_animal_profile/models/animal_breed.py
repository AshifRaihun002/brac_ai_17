from odoo import fields, models, api


class AnimalBreed(models.Model):
    _name = "animal.breed"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Animal Breed"

    name = fields.Char(string="Name", required=True, help="Name of the Breed", tracking=True)
    sequence = fields.Integer(string="Sequence", help="Used to order stages")
    asset_model_id = fields.Many2one('account.asset', string='Asset Model', domain=[('state', '=', 'model')],
                                     help='Asset model used for Calf.')
