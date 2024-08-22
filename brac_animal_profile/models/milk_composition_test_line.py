from odoo import api, fields, models


class MilkCompositionTestLine(models.Model):
    _name = 'milk.composition.test.line'
    _description = "Milk Composition Test Line"

    date = fields.Date(string="Date", help="Milk Composition Test Date")
    fat = fields.Float(string="Fat", help="Fat Content of the Milk")
    total_solid = fields.Float(string="Total Solid", help="Total Solid Content of the Milk")
    snf = fields.Float(string="SNF", help="SNF of the Milk")
    protein = fields.Float(string="Protein", help="Protein Content of the Milk")
    temperature = fields.Float(string="Temperature", help="Temperature of the Milk")
    density = fields.Float(string="Density", help="Density of the Milk")
    lactose = fields.Float(string="Lactose", help="Lactose Content of the Milk")
    added_water = fields.Float(string="Added Water", help="Added Water Content of the Milk")
    scc = fields.Float(string="SCC", help="Somatic Cell Count of the Milk")
    animal_id = fields.Many2one('animal.profile', string="Animal ID", default=lambda self: self._default_animal_id(),
                                readonly=True)

    @api.model
    def _default_animal_id(self):
        return self.env.context.get('default_animal_id')
