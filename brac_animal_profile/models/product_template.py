from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    is_animal_product = fields.Boolean(string="Is Animal?", default=False, tracking=True,
                                       help="Is this product an animal?")
    blood_percentage_id = fields.Many2one('blood.percentage', string="Genotype / Blood Level", tracking=True,
                                          help='Blood Percentage of the Animal')
    breed_id = fields.Many2one('animal.breed', related='blood_percentage_id.breed_id', string="Breed", tracking=True,
                               help="Breed of the Animal")
    is_straw_product = fields.Boolean(string='Is Straw?', default=False, tracking=True)

    @api.onchange('is_animal_product')
    def _onchange_is_animal_product(self):
        for rec in self:
            if rec.is_animal_product:
                rec.tracking = 'serial'
            else:
                rec.tracking = 'none'

    @api.onchange('is_straw_product')
    def _onchange_is_straw_product(self):
        for rec in self:
            if rec.is_straw_product:
                rec.tracking = 'lot'
            else:
                rec.tracking = 'none'
