from odoo import api, fields, models
from datetime import datetime, timedelta, date


class EmbryoTransferLine(models.Model):
    _name = 'embryo.transfer.line'
    _description = 'Embryo Transfer Line'

    date = fields.Date(string="Date", required=True, help="Date of the Task")
    product_id = fields.Many2one('product.product', string='Hormone', help="Hormone used for ET")
    day_no = fields.Integer(string="Day No", help="Day No of the Task")
    heat_check = fields.Selection([('positive', 'Positive'), ('negative', 'Negative')], string="Heat Check")
    selection_status = fields.Selection([('accepted', 'Accepted'), ('rejected', 'Rejected')], string="Selection Status",
                                        help="Selection Status of the Bull Mother")
    transfer_status = fields.Selection([('yes', 'Yes'), ('no', 'No')], string="Transfer Status",
                                       help="Embryo Transfer Status")
    pregnancy_result = fields.Selection([('positive', 'Positive'), ('negative', 'Negative')], string="Pregnancy Result",
                                        help="Result of the Test Pregnancy")
    expected_delivery_date = fields.Date(string="Expected Delivery Date", compute="_compute_expected_delivery_date",
                                         store=True, help="Expected Delivery Date of the Animal")
    actual_delivery_date = fields.Date(string="Actual Delivery Date", help="Actual Delivery Date of the Animal")
    ultrasound_result = fields.Text(string="Ultrasound Result")
    embryo_transfer_id = fields.Many2one('embryo.transfer', string="Embryo Transfer", index=True, ondelete='cascade')
    remarks = fields.Text(string="Remarks")
    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company)

    @api.depends('pregnancy_result', 'date')
    def _compute_expected_delivery_date(self):
        for rec in self:
            if rec.pregnancy_result == 'positive' and rec.date:
                rec.expected_delivery_date = rec.date + timedelta(days=280)
            else:
                rec.expected_delivery_date = False

    def _send_et_delivery_date_mail(self):
        template = self.env.ref('brac_animal_profile.et_delivery_email_template')
        future_date = fields.Date.today() + timedelta(days=15)
        delivery_mail_to_send = self.sudo().search(
            [("expected_delivery_date", "=", future_date), ("pregnancy_result", "=", "positive")])
        for record in delivery_mail_to_send:
            template.send_mail(record.id, force_send=True)

