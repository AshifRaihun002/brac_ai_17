from odoo import api, fields, models, _
from datetime import timedelta, date


class DewormingSchedule(models.Model):
    _name = 'deworming.schedule'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Deworming Schedule'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    date = fields.Date(string="Deworming Date", required=True, tracking=True)
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True, tracking=True)
    product_id = fields.Many2one('product.product', string="Medicine Name", tracking=True)
    attachment = fields.Binary(string="Attachment",
                               help="Upload a file, document, or picture", tracking=True)
    remarks = fields.Text(string="Remarks")
    next_deworming_date = fields.Date(string="Next Deworming Date", help="Next Deworming Date of the Animal",
                                      tracking=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True, tracking=True,
                                 default=lambda self: self.env.company)

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("deworming.schedule")
        values['name'] = sequence

        res = super(DewormingSchedule, self).create(values)
        return res

    def _send_next_deworming_date_mail(self):
        future_date = fields.Date.today() + timedelta(days=15)
        mail_template = self.env.ref('brac_animal_profile.deworming_email_template')
        deworming_mail_to_send = self.sudo().search(
            [("next_deworming_date", "=", future_date)])
        for record in deworming_mail_to_send:
            mail_template.send_mail(record.id, force_send=True)
