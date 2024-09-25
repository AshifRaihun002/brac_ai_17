from odoo import api, fields, models
from datetime import datetime, timedelta, date


class BreedingLine(models.Model):
    _name = 'breeding.line'
    _description = 'Breeding Line'

    date = fields.Datetime(string="Date & Time", required=True, help="Date and Time of the Task")
    type = fields.Selection([('ai', 'AI'), ('check_heat', 'Check Heat'), ('test_pregnancy', 'Test Pregnancy'),
                             ('medical_check', 'Medical Check-up')], string="Type",
                            help="Type of the task user is doing")
    heat_result = fields.Selection([('positive', 'Positive'), ('negative', 'Negative')], string="Heat Result",
                                   help="Result of the Check Heat")
    pregnancy_result = fields.Selection([('positive', 'Positive'), ('negative', 'Negative')], string="Pregnancy Result",
                                        help="Result of the Test Pregnancy")
    expected_delivery_date = fields.Date(string="Expected Delivery Date", compute="_compute_expected_delivery_date",
                                         store=True, help="Expected Delivery Date of the Animal")
    actual_delivery_date = fields.Date(string="Actual Delivery Date", help="Actual Delivery Date of the Animal")
    remarks = fields.Text(string="Remarks")
    product_id = fields.Many2one('product.product', string="Straw/Semen", help="Straw/Semen used for AI")
    bull_id = fields.Many2one('animal.profile', string="Sire", help="Which Bull's Straw/Semen is used")
    sier_blood_percentage_id = fields.Many2one(related='bull_id.blood_percentage_id', string="Genotype")
    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company)
    breeding_id = fields.Many2one('animal.breeding', string="Breeding")
    is_mail_sent = fields.Boolean(string="Is Mail Sent", default=False)

    eligible_for_ai = fields.Boolean(string="Eligible for AI", default=False)
    calving_ease = fields.Selection([('normal', 'Normal'), ('dystocia', 'Dystocia'),
                                     ('c_section', 'C Section')], string="Calving Ease")


    @api.depends('pregnancy_result', 'date')
    def _compute_expected_delivery_date(self):
        for rec in self:
            if rec.pregnancy_result == 'positive' and rec.date:
                rec.expected_delivery_date = rec.date + timedelta(days=280)
            else:
                rec.expected_delivery_date = False

    def _send_delivery_date_mail(self):
        template = self.env.ref('brac_animal_profile.breeding_email_template')
        future_date = fields.Date.today() + timedelta(days=15)
        delivery_mail_to_send = self.sudo().search(
            [("expected_delivery_date", "=", future_date), ("pregnancy_result", "=", "positive"),
             ("is_mail_sent", "=", False)])
        for record in delivery_mail_to_send:
            template.send_mail(record.id, force_send=True)
            record.write({'is_mail_sent': True})
