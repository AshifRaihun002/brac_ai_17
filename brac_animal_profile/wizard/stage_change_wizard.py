from odoo import api, fields, models, _
from odoo.exceptions import UserError


class StageChangeWizard(models.TransientModel):
    _name = 'animal.stage.change'
    _description = 'Animal Stage Change Wizard'

    animal_id = fields.Many2one('animal.profile', string='Bull ID')
    stage = fields.Selection([('quarantine', 'Quarantine'),
                              ('rearing', 'Rearing'),
                              ('trial', 'Trial'),
                              ('production', 'Production'),
                              ('breeding', 'Breeding'),
                              ('isolation', 'Isolation'),
                              ('culling', 'Culling'),
                              ('dry', 'Dry'),
                              ('lactating', 'Lactating')], string="Stage")

    @api.model
    def default_get(self, fields):
        res = super(StageChangeWizard, self).default_get(fields)
        # Get the context animal_id and set it as default
        if self.env.context.get('default_animal_id'):
            res['animal_id'] = self.env.context['default_animal_id']
        return res

    def button_confirm(self):
        if not self.stage:
            raise UserError(_('Please select a stage.'))

        self.animal_id.state = self.stage
        return {'type': 'ir.actions.act_window_close'}
