from odoo import api, fields, models


class DiseaseHistory(models.Model):
    _name = 'disease.history'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Disease History'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    date_start = fields.Date(string="Disease Start Date", required=True)
    date_end = fields.Date(string="Recovery Date")
    findings = fields.Text(string="Clinical Findings", help="Findings of the disease")
    tentative_diagnosis = fields.Text(string="Tentative Diagnosis", help="Tentative diagnosis of the disease")
    treatment = fields.Text(string="Treatment", help="Treatment of the disease")
    prognosis = fields.Text(string="Prognosis", help="Prognosis of the disease")
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True)
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True)
    animal_state = fields.Selection(related='animal_id.state', string='Current Stage of the Animal')
    attachment = fields.Binary(string="Attachment",
                               help="Upload a file, document, or picture")
    remarks = fields.Text(string="Remarks")

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("disease.history")
        values['name'] = sequence

        res = super(DiseaseHistory, self).create(values)
        return res
