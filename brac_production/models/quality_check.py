from odoo import api, fields, models, _
from odoo.exceptions import UserError


class QualityCheck(models.Model):
    _inherit = 'quality.check'

    qc_type = fields.Selection([('planning_qc', 'Planning QC'), ('filling_sealing_qc', 'Filling Sealing Printing QC'),
                                ('motility_qc', 'Motility & Intensity QC'), ('post_thaw_motility', 'Post Thaw Motility')
                                ], string='Type of QC', tracking=True)
    planning_qc_attachment = fields.Binary(string="Attachment",
                                           help="Upload a file, document, or picture")
    planning_qc_result = fields.Text(string='Result of Planning QC', tracking=True, help='Result of the Planning QC')
    animal_id = fields.Many2one('animal.profile', string='Bull ID', tracking=True, help='Select the Bull')
    animal_name = fields.Char(related='animal_id.animal_name', string='Bull Name')
    bull_station_id = fields.Many2one('bull.station', related='animal_id.bull_station_id', string='Bull Station',
                                      tracking=True)
    date_of_filling_sealing_qc = fields.Date(string='Date', tracking=True)
    processing_unit_expected_qty = fields.Float(string='Processing Unit Expected Qty', )
    filling_qty = fields.Float(string='Filling Loss', tracking=True)
    sealing_qty = fields.Float(string='Sealing Loss', tracking=True)
    printing_qty = fields.Float(string='Printing Loss', tracking=True)
    correction = fields.Float(string='Correction', tracking=True)
    remarks = fields.Text(string='Remarks', tracking=True)
    filling_qc_user_id = fields.Many2one('res.users', string='Checked By', tracking=True,
                                         default=lambda self: self.env.user)
    fsp_total_loss = fields.Float(string='Filling Sealing Printing Total Loss Qty', compute='_compute_fsp_total_loss')
    fsp_final_qty = fields.Float(string='Filling Sealing Printing Final Qty', compute='_compute_fsp_final_qty')
    qc_motility_qty = fields.Float(string='Motility (%)', tracking=True, help='After freezing Motility Percentage')
    qc_intensity_qty = fields.Selection([('1', '+'), ('2', '++'), ('3', '+++'), ('4', '++++'),
                                                 ('5', '+++++')], string='Intensity', tracking=True, help='After Freezing Intensity')
    straw_loss_qty = fields.Float(string="Number of Straw Loss", tracking=True, help="Number of straw Loss",
                                  compute='_compute_straw_loss_qty', store=True)
    straw_stored_qty = fields.Float(string="Number of Straw Stored", compute='_compute_straw_stored_qty', tracking=True,
                                    help="NUmber of Straw Stored")
    filling_sealing_qty_for_motility = fields.Float(string="Filling Sealing Printing Final Qty")
    breed_id = fields.Many2one('animal.breed', related='animal_id.breed_id', string='Breed')
    post_thaw_date = fields.Date(string='Test Date', tracking=True)
    production_date = fields.Date(string='Production Date', tracking=True)
    post_thaw_percentage = fields.Float(string='Post Thaw Motility (%)', tracking=True)
    post_thaw_intensity = fields.Float(string='Intensity', tracking=True)
    ptm_intensity = fields.Selection([('1', '+'), ('2', '++'), ('3', '+++'), ('4', '++++'),
                                                 ('5', '+++++')], string='Intensity', tracking=True)
    post_thaw_user_id = fields.Many2one('res.users', string='Post Thaw Test By', tracking=True,
                                        default=lambda self: self.env.user)
    post_thaw_remarks = fields.Text(string='Remarks')
    freezing_zone_damage_straw = fields.Float(string='Freezing Zone Damage Straw', tracking=True)
    qc_related_straw_loss = fields.Float(string='QC Related Loss', tracking=True)
    other_freezing_straw_loss = fields.Float(string='Other Loss', tracking=True)

    post_thaw_initial_qty = fields.Float(string='Post Thaw Initial Qty')
    post_thaw_qc_loss = fields.Float(string='Post Thaw QC Related Loss', tracking=True)
    post_thaw_other_loss = fields.Float(string='Post Thaw Other Loss', tracking=True)
    post_thaw_total_loss = fields.Float(string='Total Loss of Post Thaw Motility', tracking=True,
                                        compute='_compute_post_thaw_total_loss', store=True)
    post_thaw_total_stored = fields.Float(string='Total Stored', tracking=True, store=True,
                                          compute='_compute_post_thaw_total_stored')

    @api.onchange('post_thaw_percentage')
    def onchange_post_thaw_percentage(self):
        for rec in self:
            if rec.post_thaw_percentage and rec.post_thaw_percentage <= 50:
                rec.ptm_intensity = '3'
            elif rec.post_thaw_percentage and rec.post_thaw_percentage > 50:
                rec.ptm_intensity = '4'

    @api.onchange('qc_motility_qty')
    def _onchange_qc_motility_qty(self):
        for rec in self:
            if rec.qc_motility_qty and rec.qc_motility_qty <= 50:
                rec.qc_intensity_qty = '3'
            elif rec.qc_motility_qty and rec.qc_motility_qty > 50:
                rec.qc_intensity_qty = '4'

    @api.depends('post_thaw_qc_loss', 'post_thaw_other_loss')
    def _compute_post_thaw_total_loss(self):
        for rec in self:
            if rec.post_thaw_qc_loss or rec.post_thaw_other_loss:
                rec.post_thaw_total_loss = (rec.post_thaw_qc_loss + rec.post_thaw_other_loss)

    @api.depends('post_thaw_total_loss', 'post_thaw_initial_qty')
    def _compute_post_thaw_total_stored(self):
        for rec in self:
            if rec.post_thaw_total_loss or rec.post_thaw_initial_qty:
                rec.post_thaw_total_stored = (rec.post_thaw_initial_qty - rec.post_thaw_total_loss)

    def _move_post_thaw_loss_to_stock(self):
        for rec in self:
            if rec.qc_type == 'post_thaw_motility' and rec.picking_id and rec.post_thaw_total_loss > 0:
                # lot_id = False
                # for move_line in rec.picking_id.move_line_ids:
                #     if move_line.product_id == rec.product_id:
                #         lot_id = move_line.lot_id
                #         break

                move_lines = [(0, 0, {
                    'product_id': rec.product_id.id,
                    'product_uom_id': rec.product_id.uom_id.id,
                    'quantity': rec.post_thaw_total_loss,
                    'location_id': rec.picking_id.location_id.id,
                    'location_dest_id': rec.picking_id.location_id.warehouse_id.qc_location_id.id,
                    'lot_id': rec.lot_id.id if rec.lot_id else False,
                })]

                picking_vals = {
                    'location_id': rec.picking_id.location_id.id,
                    'location_dest_id': rec.picking_id.location_id.warehouse_id.qc_location_id.id,
                    'picking_type_id': self.env['stock.picking.type'].sudo().search(
                        [('code', '=', 'internal'),
                         ('warehouse_id', '=', rec.picking_id.location_id.warehouse_id.id)],limit=1).id,
                    'move_line_ids': move_lines,
                    'origin': f"Post Thaw Motility Ref - {rec.name}",
                    'scheduled_date': fields.Date.context_today(self),
                }

                picking = self.env['stock.picking'].sudo().create(picking_vals)

                picking.sudo().button_validate()


    def do_pass(self):
        res = super().do_pass()
        if self.qc_type == 'filling_sealing_qc':
            if not self.animal_id:
                raise UserError(_("Please Select Bull ID"))
            self.production_id.sudo().write({
                'state': 'freezing_zone',
                'filling_sealing_printing_final_qty': self.fsp_final_qty
            })
        if self.qc_type == 'motility_qc':
            if self.animal_id.animal_type == 'bull' and self.qc_motility_qty < 50:
                raise UserError(_("Motility % should be greater than 50% and Intensity should be selected"))
            elif self.animal_id.animal_type == 'buck' and self.qc_motility_qty < 40:
                raise UserError(_("Motility % should be greater than 40% and Intensity should be selected"))
            else:
                self.production_id.sudo().write({
                    'state': 'processing_unit_mi',
                    'final_qc_qty': self.straw_stored_qty,
                    'product_qty': self.straw_stored_qty
                })
        if self.qc_type == 'post_thaw_motility':
            if self.picking_id:
                if self.animal_id and self.animal_id.animal_type == 'bull' and self.post_thaw_percentage < 50:
                    raise UserError(_("Motility % should be greater than 50% and Intensity should be selected"))

                self._move_post_thaw_loss_to_stock()

                # for move in self.picking_id.move_ids_without_package:
                #     if move.product_id.id == self.product_id.id:  # Ensure this matches the QC's product
                #         move.quantity = self.post_thaw_total_stored

                # Check if all related QC are passed
                related_qcs = self.env['quality.check'].sudo().search([
                    ('picking_id', '=', self.picking_id.id),
                    ('qc_type', '=', 'post_thaw_motility')
                ])

                all_passed = all(qc.quality_state == 'pass' for qc in related_qcs)

                if all_passed:
                    self.picking_id.sudo().write({
                        'state': 'qc_passed',
                    })

        return res

    def do_fail(self):
        res = super().do_fail()
        if self.qc_type == 'filling_sealing_qc':
            if not self.animal_id:
                raise UserError(_("Please Select Bull ID"))
            self.production_id.write({
                'state': 'filling_sealing_qc_fail',
            })
        if self.qc_type == 'motility_qc':
            self.production_id.sudo().write({
                'state': 'processing_unit_mi_fail',
            })
        if self.qc_type == 'post_thaw_motility':
            if self.picking_id:
                self.picking_id.sudo().write({
                    'state': 'qc_failed',
                })
        return res

    @api.depends('filling_qty', 'sealing_qty', 'printing_qty')
    def _compute_fsp_total_loss(self):
        for rec in self:
            rec.fsp_total_loss = rec.filling_qty + rec.sealing_qty + rec.printing_qty

    @api.depends('processing_unit_expected_qty', 'fsp_total_loss')
    def _compute_fsp_final_qty(self):
        for rec in self:
            rec.fsp_final_qty = rec.processing_unit_expected_qty - rec.fsp_total_loss

    @api.depends('filling_sealing_qty_for_motility', 'straw_loss_qty')
    def _compute_straw_stored_qty(self):
        for rec in self:
            rec.straw_stored_qty = rec.filling_sealing_qty_for_motility - rec.straw_loss_qty

    @api.depends('freezing_zone_damage_straw', 'qc_related_straw_loss', 'other_freezing_straw_loss')
    def _compute_straw_loss_qty(self):
        for rec in self:
            if rec.freezing_zone_damage_straw or rec.qc_related_straw_loss or rec.other_freezing_straw_loss:
                rec.straw_loss_qty = rec.freezing_zone_damage_straw + rec.qc_related_straw_loss + rec.other_freezing_straw_loss
