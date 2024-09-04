from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class RFQTimeExtensionWizard(models.TransientModel):
    _name = 'rfq.time.extension.wizard'

    rfq_id = fields.Many2one(
        comodel_name='request.for.quotation',
        string="RFQ Reference No",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )

    submission_date = fields.Datetime(string='submission Date')
    opening_date = fields.Datetime(string='Opening Date')
    proposal_submission_date = fields.Datetime(string='Proposal Submission Date')
    proposal_opening_date = fields.Datetime(string='Proposal Opening Date')

    def action_time_extension(self):
        self.ensure_one()
        # Get the context and other required data
        context = self.env.context
        # Find the relevant RFQ record(s) to update, e.g., by using some domain or context
        rfq_record = self.env['request.for.quotation'].search([('id', '=', self.rfq_id.id)], limit=1)

        if rfq_record:
            # Update the delivery schedule fields
            rfq_record.write({
                'tender_submission_date': self.submission_date,
                'tender_opening_date': self.opening_date,
            })