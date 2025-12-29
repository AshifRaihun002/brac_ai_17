from odoo import api, fields, models, _
from odoo.exceptions import UserError


class StageChangeWizardAISP(models.TransientModel):
    _name = 'aisp.stage.change'
    _description = 'AISP Stage Change Wizard'

    aisp_id = fields.Many2one('res.partner', string='AISP ID')
    aisp_status = fields.Selection([
        ('training', 'Training'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('drop_out', 'Drop Out'),
        ('terminated', 'Terminated'),
        ('retired', 'Retired'),
    ], string='Status', default='training', tracking=True)
    discontinuation_reason = fields.Selection(string='Discontinuation Reason', selection=[
        ('other', 'Other'),
        ('due_to_inactivity', 'Due to Inactivity'),
        ('due_to_discontinuation', 'Due to Discontinuation'),
        ('death', 'Due to Death'),
        ('due_to_disagreement', 'Due to Disagreement'),
        ('due_to_termination', 'Due to Termination'),
    ])
    retirement_reason = fields.Selection(string='Retirement Reason', selection=[('death', 'Due to Death'),
                                                                                ('retirement',
                                                                                 'Completion of service'),
                                                                                ('force_retirement',
                                                                                 'Early Retirement'),
                                                                                ('due_to_accident', 'Accident'), ],
                                         copy=False)
    discontinuation_note = fields.Text(string='Discontinuation Note')
    retirement_form = fields.Binary(string='Retirement Form Attachment')
    retirement_date = fields.Date(string='Retirement Date', copy=False)

    @api.model
    def default_get(self, fields):
        res = super(StageChangeWizardAISP, self).default_get(fields)
        # Get the context animal_id and set it as default
        if self.env.context.get('default_aisp_id'):
            res['aisp_id'] = self.env.context['default_aisp_id']
        return res

    def button_confirm(self):
        if not self.aisp_status:
            raise UserError(_('Please select a stage.'))

        if self.aisp_status == self.aisp_id.aisp_status:
            raise UserError(_('The AISP is already in {} stage'.format(
                dict(self._fields['aisp_status'].selection).get(self.aisp_status))))

        if self.aisp_status not in ('active', 'retired') and not self.discontinuation_reason:
            raise UserError(_('Please provide a Discontinuation'))
        if self.aisp_status != 'active':
            # Update the context to pass the discontinuation_reason to the write method
            self.aisp_id.date_of_discontinuation = fields.date.today()
            if self.aisp_status != 'retired':
                self.aisp_id.retirement_date = self.retirement_date
            self.aisp_id.discontinuation_reason = self.discontinuation_reason
            self.aisp_id.retirement_reason = self.retirement_reason
            self.aisp_id.retirement_form = self.retirement_form
            if self.discontinuation_reason == 'other':
                self.aisp_id.discontinuation_note = self.discontinuation_note
        else:
            if self.aisp_id.aisp_status == 'retired' and self.aisp_status != 'retired':
                raise UserError(_('Cannot Active an AISP from Retired'))
            if not all([self.aisp_id.training_date_from, self.aisp_id.training_date_to,
                        self.aisp_id.training_institution, self.aisp_id.internship_date_from,
                        self.aisp_id.internship_date_to, self.aisp_id.training_certificate]):
                raise UserError(_('Please provide training and internship details'))

        self.aisp_id.aisp_status = self.aisp_status
        if self.aisp_status == 'active':
            self.aisp_id.is_inactive_mail_sent = False
        return {'type': 'ir.actions.act_window_close'}
