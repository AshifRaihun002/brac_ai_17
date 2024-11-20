from odoo import api, fields, models


class TestHistory(models.Model):
    _name = 'test.history'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Test History'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    date = fields.Date(string="Test Date", required=True)
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True)
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True)
    test_name = fields.Text(string="Test Name", required=True)
    test_result = fields.Selection([('positive', 'Positive (+Ve)'), ('negative', 'Negative (-Ve)')])
    attachment = fields.Binary(string="Attachment",
                               help="Upload a file, document, or picture")
    remarks = fields.Text(string="Remarks")

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("test.history")
        values['name'] = sequence

        res = super(TestHistory, self).create(values)
        return res
