from odoo import api, fields, models


class TrialLine(models.Model):
    _name = 'trial.line'
    _description = 'Trial Line'

    date = fields.Date(string="Date")
    trial_type = fields.Selection([('1', '1'), ('2', '2')], string="Trial Number")
    ejaculation_number = fields.Selection([('1', '1'), ('2', '2')], string="Ejaculation Number")
    reaction_score = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4')], string="Reaction")
    mounting_score = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4')], string="Mounting")
    thrusting_score = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4')], string="Thrusting")
    remarks = fields.Text(string="Remarks")
    animal_id = fields.Many2one('animal.profile', string="Animal", index=True, ondelete='cascade',
                                default=lambda self: self._default_animal_id(), readonly=True)

    @api.model
    def _default_animal_id(self):
        return self.env.context.get('default_animal_id')
