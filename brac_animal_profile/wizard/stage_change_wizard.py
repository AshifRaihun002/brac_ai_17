from odoo import api, fields, models, _
from odoo.exceptions import UserError


class StageChangeWizard(models.TransientModel):
    _name = 'animal.stage.change'
    _description = 'Animal Stage Change Wizard'

    animal_id = fields.Many2one('animal.profile', string='Animal ID')
    from_stage = fields.Selection(related='animal_id.state', string="Current Stage")
    stage = fields.Selection([('quarantine', 'Quarantine'),
                              ('rearing', 'Rearing'),
                              ('trial', 'Trial'),
                              ('production', 'Production'),
                              ('breeding', 'Breeding'),
                              ('isolation', 'Isolation'),
                              ('dry', 'Dry'),
                              ('lactating', 'Lactating')], string="New Stage")
    lactation_start_date = fields.Date(string='Lactation Start Date')
    lactation_end_date = fields.Date(string='Lactation End Date')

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

        if self.stage == 'lactating' and not self.lactation_start_date:
            raise UserError(_('Please provide the Lactation Start Date!'))
        if self.stage == 'lactating':
            # Update the context to pass the lactation start date to the write method
            self = self.with_context(lactation_start_date=self.lactation_start_date)

        if self.from_stage == 'lactating' and self.stage != 'lactating' and not self.lactation_end_date:
            raise UserError(_('Please provide the Lactation End Date!'))
        if self.from_stage == 'lactating' and self.stage != 'lactating':
            # Update the context to pass the lactation end date to the write method
            self = self.with_context(lactation_end_date=self.lactation_end_date)

        self.animal_id.state = self.stage
        return {'type': 'ir.actions.act_window_close'}
