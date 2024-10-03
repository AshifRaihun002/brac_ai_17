from odoo import api, fields, models


class MilkProductionLine(models.Model):
    _name = 'milk.production.line'
    _description = "Milk Production"

    date = fields.Date(string="Date", required=True)
    period = fields.Selection([('morning', 'Morning'), ('evening', 'Evening'), ('noon', 'Noon')], string="Period")
    quantity = fields.Float(string="Total Quantity")
    uom_id = fields.Many2one('uom.uom', string="UOM")
    animal_id = fields.Many2one('animal.profile', string="Animal ID")
    lactating_history_id = fields.Many2one('lactating.history.line', string='Lactation No.')

    @api.onchange('animal_id')
    def _onchange_animal_id(self):
        """
        Automatically set the latest lactation number for the selected animal_id.
        """
        if self.animal_id:
            # Find the latest lactation history line for the selected animal
            latest_lactation = self.env['lactating.history.line'].sudo().search(
                [('animal_id', '=', self.animal_id.id)],
                order='name desc', limit=1
            )
            # Set the lactation number in the lactating_history_id field
            self.lactating_history_id = latest_lactation.id if latest_lactation else False
