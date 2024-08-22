from odoo import api, fields, models


class MilkProduction(models.Model):
    _name = 'milk.production.line'
    _description = "Milk Production"

    date = fields.Date(string="Date", required=True)
    period = fields.Selection([('morning', 'Morning'), ('evening', 'Evening'), ('noon', 'Noon')], string="Period")
    quantity = fields.Float(string="Total Quantity")
    uom_id = fields.Many2one('uom.uom', string="UOM")
    animal_id = fields.Many2one('animal.profile', string="Animal ID", default=lambda self: self._default_animal_id(),
                                readonly=True)

    @api.model
    def _default_animal_id(self):
        return self.env.context.get('default_animal_id')
