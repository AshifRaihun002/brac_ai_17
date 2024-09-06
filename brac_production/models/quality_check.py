from odoo import api, fields, models, _


class QualityCheck(models.Model):
    _inherit = 'quality.check'

    qc_type = fields.Selection([('planning_qc', 'Planning QC'), ('filling_sealing_qc', 'Filling Sealing Printing QC'),
                                ('motility_qc', 'Motility & Intensity QC')], string='Type of QC', tracking=True)
    planning_qc_attachment = fields.Binary(string="Attachment",
                                           help="Upload a file, document, or picture")
    planning_qc_result = fields.Text(string='Result of Planning QC', tracking=True, help='Result of the Planning QC')
    animal_id = fields.Many2one('animal.profile', string='Bull ID', tracking=True, help='Select the Bull')
    animal_name = fields.Char(related='animal_id.animal_name', string='Bull Name')
    bull_station_id = fields.Many2one(related='animal_id.bull_station_id', string='Bull Station', tracking=True)
    date_of_filling_sealing_qc = fields.Date(string='Date', tracking=True)
    filling_qty = fields.Float(string='Filling', tracking=True)
    sealing_qty = fields.Float(string='Sealing', tracking=True)
    printing_qty = fields.Float(string='Printing', tracking=True)
    correction = fields.Float(string='Correction', tracking=True)
    remarks = fields.Text(string='Remarks', tracking=True)
    filling_qc_user_id = fields.Many2one('res.users', string='Checked By', tracking=True,
                                         default=lambda self: self.env.user)
    qc_motility_qty = fields.Float(string='Motility (%)', tracking=True, help='After freezing Motility Percentage')
    qc_intensity_qty = fields.Float(string='Intensity', tracking=True, help='After Freezing Intensity')
    straw_loss_qty = fields.Float(string="Number of Straw Loss", tracking=True, help="Number of straw Loss")
    straw_stored_qty = fields.Float(string="Number of Straw Stored", tracking=True, help="NUmber of Straw Stored")

    def do_pass(self):
        res = super().do_pass()
        self.production_id.sudo().write({
            'state': 'freezing_zone',
        })
        return res

    def do_fail(self):
        res = super().do_fail()
        self.production_id.write({
            'state': 'filling_sealing_qc_fail',
        })
        return res
