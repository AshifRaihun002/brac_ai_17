from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class BullChangeRoadmapWizard(models.TransientModel):
    _name = 'bull.change.roadmap.wizard'
    _description = 'Change Bull Roadmap'

    current_roadmap_id = fields.Many2one('misl.roadmap', string='Current Roadmap')
    new_roadmap_id = fields.Many2one('misl.roadmap', string='New Roadmap')
    current_roadmap_start_date = fields.Date(string='Current Roadmap Start Date')
    current_roadmap_end_date = fields.Date(string='Current Roadmap End Date')
    new_roadmap_entry_date = fields.Date(string='New Roadmap Entry Date')
    new_roadmap_end_date = fields.Date(string='New Roadmap End Date')
    animal_id = fields.Many2one('animal.profile', string='Animal')

    @api.model
    def default_get(self, fields):
        res = super(BullChangeRoadmapWizard, self).default_get(fields)
        # Get the context animal_id and set it as default
        if self.env.context.get('default_animal_id'):
            res['animal_id'] = self.env.context['default_animal_id']
            res['current_roadmap_id'] = self.env.context['default_current_roadmap_id'] if self.env.context.get('default_current_roadmap_id') else False
            res['current_roadmap_start_date'] = self.env.context['default_current_roadmap_start_date'] if self.env.context.get('default_current_roadmap_start_date') else False
            res['current_roadmap_end_date'] = self.env.context['default_current_roadmap_end_date'] if self.env.context.get('default_current_roadmap_end_date') else False
        return res

    def change_roadmap(self):
        for record in self:
            if record.new_roadmap_id and record.new_roadmap_entry_date and record.new_roadmap_end_date and record.animal_id:
                if record.current_roadmap_id.id == record.new_roadmap_id.id:
                    raise UserError(_('You cannot change the roadmap to the same roadmap!'))

                record.animal_id.roadmap_id = record.new_roadmap_id.id
                record.animal_id.roadmap_start_date = record.new_roadmap_entry_date
                record.animal_id.roadmap_end_date = record.new_roadmap_end_date

                self.env['animal.roadmap.history'].sudo().create({
                    'animal_id': record.animal_id.id,
                    'roadmap_id': record.current_roadmap_id.id,
                    'start_date': record.current_roadmap_start_date,
                    'end_date': record.current_roadmap_end_date,
                })
                # if record.current_roadmap_start_date and record.current_roadmap_start_date > record.current_roadmap_end_date:
                #     raise UserError(_('Current Roadmap Start Date cannot be greater than Current Roadmap End Date!'))
                # if record.new_roadmap_entry_date > record.new_roadmap_end_date:
                #     raise UserError(_('New Roadmap Entry Date cannot be greater than New Roadmap End Date!'))

            else:
                raise UserError(_('Please fill all the required fields!'))
