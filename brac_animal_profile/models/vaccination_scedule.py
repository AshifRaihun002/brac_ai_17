from odoo import api, fields, models
from datetime import timedelta, date


class VaccinationSchedule(models.Model):
    _name = 'vaccination.schedule'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Vaccination Schedule'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    vaccination_due_date = fields.Date(string="Vaccination Due Date", required=True, tracking=True)
    date = fields.Date(string="Vaccination Actual Date", required=True, tracking=True)
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True, tracking=True)
    product_id = fields.Many2one('product.product', string="Vaccine Name", tracking=True)
    attachment = fields.Binary(string="Attachment",
                               help="Upload a file, document, or picture", tracking=True)
    remarks = fields.Text(string="Remarks")
    next_vaccination_date = fields.Date(string="Next Vaccination Date", help="Next Vaccination Date of the Animal",
                                        tracking=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True, tracking=True,
                                 default=lambda self: self.env.company)

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("vaccination.schedule")
        values['name'] = sequence

        res = super(VaccinationSchedule, self).create(values)
        return res

    def _send_next_vaccination_date_mail(self):
        future_date = fields.Date.today() + timedelta(days=15)
        mail_template = self.env.ref('brac_animal_profile.vaccination_email_template')
        vaccination_mail_to_send = self.sudo().search(
            [("next_vaccination_date", "=", future_date)])
        for record in vaccination_mail_to_send:
            mail_template.send_mail(record.id, force_send=True)
