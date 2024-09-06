from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MrpProductionStraw(models.Model):
    _inherit = 'mrp.production'

    planning_id = fields.Many2one('production.planning', string='Planning', help='Select Planning for the Production',
                                  tracking=True)
    group_id = fields.Many2one('production.grouping', string='Group', help='Select Group for the Production',
                               tracking=True)
    breed_ids = fields.Many2many('animal.breed', string='Breeds', help='Select Breeds for the Production',
                                 tracking=True)
    animal_ids = fields.Many2many('animal.profile', string='Bulls', help='Select Bulls for the Production',
                                  tracking=True)
    state = fields.Selection(
        selection_add=[('semen_collection', 'Semen Collection'), ('processing_unit', 'Processing Unit'),
                       ('filling_sealing_qc', 'Filling Sealing QC'), ('filling_sealing_qc_fail', 'Filling Sealing QC Failed'),
                       ('freezing_zone', 'Freezing Zone'), ('processing_unit_mi', 'Processing Unit M&i'), ('done',)],
        ondelete={'semen_collection': 'cascade', 'processing_unit': 'cascade',
                  'filling_sealing_qc': 'cascade', 'filling_sealing_qc_fail': 'cascade', 'freezing_zone': 'cascade',
                  'processing_unit_mi': 'cascade'})

    first_ejaculation_qty = fields.Float(string='First Ejaculation Qty', tracking=True,
                                         help='First Ejaculation quantity')
    second_ejaculation_qty = fields.Float(string='Second Ejaculation Qty', tracking=True,
                                          help='Second Ejaculation quantity')
    total_ejaculation_qty = fields.Float(string='Total Ejaculation Qty', tracking=True,
                                         compute='_compute_total_ejaculation_qty',
                                         help='Total Ejaculation quantity')
    final_qc_qty = fields.Float(string='Final QC Qty', tracking=True, help='Final quantity of QC')
    processing_unit_expected_straw_qty = fields.Float(string='Processing Unit Expected Straw Qty', tracking=True,
                                                      help='Expected Straw quantity of Processing Unit')
    diluter_added = fields.Float(string='Diluter Added', tracking=True, help='Diluter Added')
    semen_diluter_qty = fields.Float(string='Semen + Diluter Qty', tracking=True,
                                     help='Total quantity of semen and diluter')
    numner_of_straw_printed = fields.Float(string='Number of Straw Printed', tracking=True)
    raw_semen_motility = fields.Float(string='Raw Semen Motility', tracking=True)
    raw_semen_intensity = fields.Float(string='Raw Semen Intensity', tracking=True)
    after_dilution_motility = fields.Float(string='After Dilution Motility', tracking=True)
    after_dilution_intensity = fields.Float(string='After Dilution Intensity', tracking=True)

    @api.depends('first_ejaculation_qty', 'second_ejaculation_qty')
    def _compute_total_ejaculation_qty(self):
        for rec in self:
            rec.total_ejaculation_qty = rec.first_ejaculation_qty + rec.second_ejaculation_qty

    def button_semen_collection(self):
        for rec in self:
            if not rec.total_ejaculation_qty:
                raise UserError(_('Please enter the Ejaculation Quantity!'))
            else:
                rec.state = 'semen_collection'

    def button_processing_unit(self):
        for rec in self:
            if rec.state == 'semen_collection':
                rec.state = 'processing_unit'

    def check_filling_sealing_quality(self):
        self.ensure_one()  # Ensure this method is called on a single record
        qc_type = 'filling_sealing_qc'
        quality_check_obj = self.env['quality.check']
        team_id = self.env['quality.alert.team'].sudo().search([], limit=1).id
        test_type = self.env['quality.point.test_type'].sudo().search([('technical_name', '=', 'passfail')], limit=1).id

        # Create the Quality Check form with the required default values
        quality_check = quality_check_obj.sudo().create({
            'qc_type': qc_type,
            'production_id': self.id,  # Link to this manufacturing order
            'measure_on': 'operation',  # Assuming 'operation' is the correct measure_on value
            'team_id': team_id,
            'test_type_id': test_type
        })

        # Open the Quality Check form view
        return {
            'type': 'ir.actions.act_window',
            'name': _('Quality Check'),
            'view_mode': 'form',
            'res_model': 'quality.check',
            'res_id': quality_check.id,
            'target': 'current',  # Opens the form in a popup window
        }


