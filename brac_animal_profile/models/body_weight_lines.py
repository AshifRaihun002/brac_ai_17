from odoo import api, fields, models


class BodyWeight(models.Model):
    _name = 'body.weight'
    _description = 'Body Weight'

    date = fields.Date(string="Date", required=True)
    body_weight = fields.Float(string="Body Weight", help="Body Weight of the Animal")
    uom_id = fields.Many2one('uom.uom', string="UoM", required=True)
    animal_id = fields.Many2one('animal.profile', string="Animal", index=True, ondelete='cascade',
                                default=lambda self: self._default_animal_id(), readonly=True)
    stage = fields.Selection([('quarantine', 'Quarantine'),
                              ('rearing', 'Rearing'),
                              ('trial', 'Trial'),
                              ('production', 'Production'),
                              ('isolation', 'Isolation'),
                              ('culling', 'Culling'),
                              ('dry', 'Dry')],
                             help="Stage of the Animal when this body weight line is entered", compute="_compute_stage", store=True)

    @api.model
    def _default_animal_id(self):
        return self.env.context.get('default_animal_id')

    @api.depends('animal_id')
    def _compute_stage(self):
        for rec in self:
            rec.stage = rec.animal_id.state

