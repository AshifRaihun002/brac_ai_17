from odoo import api, fields, models


class RearingLine(models.Model):
    _name = 'rearing.line'
    _description = 'Rearing Line'

    date = fields.Date(string="Date", required=True)
    body_weight = fields.Float(string="Body Weight", help="Body Weight of the Animal")
    height = fields.Float(string="Height", help="Height of the Animal")
    testicular_size = fields.Float(string="Testicular Size", help="Testicular Size of the Animal")
    bcs_score = fields.Selection([('2', '2'), ('2_5', '2.5'), ('3', '3'), ('3_5', '3.5'), ('4', '4'),
                                 ('4_5', '4.5'), ('5', '5')], string="BCS Score")
    remarks = fields.Text(string="Remarks")
    first_heat_date = fields.Date(string="First Heat Date", help="First Heat Date of the Heifer")
    body_structure = fields.Text(string="Body Structure", help="Body Structure of the Animal")
    animal_id = fields.Many2one('animal.profile', string="Animal", index=True, ondelete='cascade',
                                default=lambda self: self._default_animal_id(), readonly=True)
    animal_type = fields.Selection(related='animal_id.animal_type', store=True)

    @api.model
    def _default_animal_id(self):
        return self.env.context.get('default_animal_id')
