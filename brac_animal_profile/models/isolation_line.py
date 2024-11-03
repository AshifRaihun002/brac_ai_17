from odoo import api, fields, models


class IsolationLine(models.Model):
    _name = 'isolation.line'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Isolation Line'

    start_date = fields.Date(string="Isolation Start Date", required=True, help="Isolation Start Date of the Animal")
    end_date = fields.Date(string="Isolation End Date", help="Isolation End Date of the Animal")
    weight = fields.Float(string="Weight", help="Weight of the Animal at isolation")
    uom_id = fields.Many2one('uom.uom', string="UoM")
    height = fields.Float(string="Height", help="Height of the Animal at isolation")
    bcs_score = fields.Selection([('2', '2'), ('2_5', '2.5'), ('3', '3'), ('3_5', '3.5'), ('4', '4'),
                                 ('4_5', '4.5'), ('5', '5')], string="BCS Score")
    animal_id = fields.Many2one('animal.profile', string="Animal ID", default=lambda self: self._default_animal_id(),
                                readonly=True)
    findings = fields.Text(string=" Clinical Findings")
    tentative_diagnosis = fields.Text(string="Tentative Diagnosis")
    treatment = fields.Text(string="Treatment")
    remarks = fields.Text(string="Remarks")
    recovery_date = fields.Date(string="Recovery Date")

    @api.model
    def _default_animal_id(self):
        return self.env.context.get('default_animal_id')

    @api.model
    def create(self, values):
        # Create the Isolation Line record
        res = super(IsolationLine, self).create(values)

        # Automatically create a related Disease History record
        self.env['disease.history'].sudo().create({
            'date_start': res.start_date,
            'date_end': res.recovery_date,
            'findings': res.findings,
            'tentative_diagnosis': res.tentative_diagnosis,
            'treatment': res.treatment,
            'bull_station_id': res.animal_id.bull_station_id.id if res.animal_id.bull_station_id else None,
            'animal_id': res.animal_id.id,
            'remarks': res.remarks,
        })

        return res
