from odoo import fields, models, api


class AnimalSheds(models.Model):
    _name = "animal.shed"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Animal Sheds"

    name = fields.Char(string="Name", required=True, help="Name of the Animal Sheds", tracking=True)
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True,
                                      help="Bull Station of the Animal", tracking=True)
    sequence = fields.Integer(string="Sequence", help="Used to order stages")
