from odoo import api, fields, models, _
from datetime import timedelta, date


class QualityCheckBrac(models.Model):
    _name = 'quality.check.brac'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'BRAC Quality Check'

    name = fields.Char(string='Reference', readonly=True, copy=False, default='New', required=True)
    report_type = fields.Selection(
        [('sperm_morphology', 'Sperm Morphology'), ('bacterial_load_test', 'Bacterial Load Test'),
         ('swelling_test', 'Hypo Osmotic Swelling test'), ('incubation_test', 'Incubation / Thermoresistance test'),
         ('sperm_concentration_test', 'Sperm Concentration Test'), ('calibration_sheet', 'Calibration Sheet')],
        string='Report Type', tracking=True)
    date = fields.Date(string='Test Date', required=True, tracking=True)
    product_id = fields.Many2one('product.product', string='Item', tracking=True)
    quantity = fields.Float(string='Quantity', tracking=True)
    remarks = fields.Text(string='Remarks')
    next_test_date = fields.Date(string='Next Test Date', tracking=True)
    attachment = fields.Binary(string='Attachment')
    animal_id = fields.Many2one('animal.profile', string='Bull')
    test_name = fields.Char(string='Test Name', tracking=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('quality.check.brac') or _('New')
        return super(QualityCheckBrac, self).create(vals)

    def _send_next_qc_date_mail(self):
        future_date = fields.Date.today() + timedelta(days=15)
        mail_template = self.env.ref('brac_production.other_qc_email_template')
        qc_mail_to_send = self.sudo().search(
            [("next_test_date", "=", future_date), ('report_type', '=', 'calibration_sheet')])
        for record in qc_mail_to_send:
            mail_template.send_mail(record.id, force_send=True)
