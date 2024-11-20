from odoo import fields, models, api
from odoo.osv import expression


class BloodPercentage(models.Model):
    _name = "blood.percentage"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Blood Percentage"
    _rec_names_search = ['name', 'breed_id']

    name = fields.Char(string="Blood Percentage", required=True, help="Name of the Blood Percentage", tracking=True)
    breed_id = fields.Many2one('animal.breed', string="Breed", required=True, help="Breed of the Animal")
    sequence = fields.Integer(string="Sequence", help="Used to order stages")

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.name} - {rec.breed_id.name}"

