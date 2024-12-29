from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MrpProductionStraw(models.Model):
    _inherit = 'mrp.production'

    planning_id = fields.Many2one('production.planning', string='Planning', help='Select Planning for the Production',
                                  tracking=True)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station', tracking=True,
                                      help='Bull Station for the Manufacturing Order')
    group_id = fields.Many2one('production.grouping', string='Group', help='Select Group for the Production',
                               tracking=True)
    breed_id = fields.Many2one('animal.breed', string='Breed', help='Select Breed for the Production',
                               tracking=True, domain="[('id', 'in', breed_domain_ids)]")
    animal_id = fields.Many2one('animal.profile', string='Bull', help='Select Bull for the Production',
                                tracking=True, domain="[('id', 'in', animal_domain_ids)]")
    state = fields.Selection(
        selection_add=[('semen_collection_one', 'First Semen Collection'),
                       ('semen_collection_two', 'Second Semen Collection'),
                       ('semen_collection', 'Semen Collection Done'), ('processing_unit', 'Processing Unit Done'),
                       ('filling_sealing_qc_fail', 'Filling Sealing QC Failed'),
                       ('freezing_zone', 'Freezing Zone'), ('processing_unit_mi', 'Processing Unit M&I'),
                       ('processing_unit_mi_fail', 'Processing Unit M&i Failed'), ('done',)],
        ondelete={'semen_collection': 'cascade', 'processing_unit': 'cascade',
                  'filling_sealing_qc': 'cascade', 'filling_sealing_qc_fail': 'cascade', 'freezing_zone': 'cascade',
                  'processing_unit_mi': 'cascade'})

    first_ejaculation_qty = fields.Float(string='First Ejaculation Qty (ml)', tracking=True,
                                         help='First Ejaculation quantity')
    second_ejaculation_qty = fields.Float(string='Second Ejaculation Qty (ml)', tracking=True,
                                          help='Second Ejaculation quantity')
    total_ejaculation_qty = fields.Float(string='Total Ejaculation Qty (ml)', tracking=True,
                                         compute='_compute_total_ejaculation_qty',
                                         help='Total Ejaculation quantity')
    final_qc_qty = fields.Float(string='Final QC Qty', tracking=True, help='Final quantity of QC')
    processing_unit_expected_straw_qty = fields.Float(string='Processing Unit Expected Straw Qty (First Ejaculation)',
                                                      tracking=True, help='Expected Straw quantity of Processing Unit')
    processing_unit_qty = fields.Float(string='Processing Unit Qty', tracking=True,
                                       help='Expected Straw quantity of Processing Unit')
    diluter_added = fields.Float(string='Diluter Added', tracking=True, help='Diluter Added')
    semen_diluter_qty = fields.Float(string='Semen + Diluter Qty', tracking=True,
                                     help='Total quantity of semen and diluter', compute='_compute_semen_diluter_qty',
                                     store=True)
    number_of_straw_printed = fields.Float(string='Number of Straw Printed', tracking=True)
    raw_semen_motility = fields.Float(string='Raw Semen Motility (%)', tracking=True)
    raw_semen_intensity = fields.Selection([('1', '+'), ('2', '++'), ('3', '+++'), ('4', '++++'), ('5', '+++++')],
                                           string='Raw Semen Intensity', tracking=True)
    after_dilution_motility = fields.Float(string='After Dilution Motility (%)', tracking=True)
    after_dilution_intensity = fields.Selection([('1', '+'), ('2', '++'), ('3', '+++'), ('4', '++++'),
                                                 ('5', '+++++')], string='After Dilution Intensity', tracking=True)
    filling_sealing_printing_final_qty = fields.Float(string='Filling Sealing Printing Final Qty')

    production_type = fields.Selection([('semen_straw', 'Straw'), ('other', 'Others')], default='semen_straw',
                                       tracking=True, help='Type of the Production')
    straw_product_domain_ids = fields.Many2many('product.product', compute='_compute_straw_product_domain_ids',
                                                store=True)
    breed_domain_ids = fields.Many2many('animal.breed', compute='_compute_breed_domain_ids')
    animal_domain_ids = fields.Many2many('animal.profile', compute='_compute_animal_domain_ids')
    concentration_raw_semen = fields.Float(string='Concentration Raw Semen (Million/ml)')
    progressive_motility = fields.Float(string='Progressive Motility(%)')
    processing_unit_expected_straw_qty_two = fields.Float(string='Processing Unit Expected Straw Qty '
                                                                 '(Second)', tracking=True,
                                                      help='Expected Straw quantity of Processing Unit')
    second_diluter_added = fields.Float(string='Diluter Added (Second)', tracking=True, help='Diluter Added')
    second_semen_diluter_qty = fields.Float(string='Semen + Diluter Qty (Second)', tracking=True,
                                            help='Total quantity of semen and diluter',
                                            compute='_compute_second_semen_diluter_qty', store=True)
    second_number_of_straw_printed = fields.Float(string='Number of Straw Printed (Second)', tracking=True)
    second_raw_semen_motility = fields.Float(string='Raw Semen Motility (Second) (%)', tracking=True)
    second_raw_semen_intensity = fields.Selection([('1', '+'), ('2', '++'), ('3', '+++'), ('4', '++++'),
                                                   ('5', '+++++')], string='Raw Semen Intensity (Second)', tracking=True)
    second_after_dilution_motility = fields.Float(string='After Dilution Motility (Second) (%)', tracking=True)
    second_after_dilution_intensity = fields.Selection([('1', '+'), ('2', '++'), ('3', '+++'), ('4', '++++'),
                                                         ('5', '+++++')], string='After Dilution Intensity (Second)', tracking=True)
    second_concentration_raw_semen = fields.Float(string='Second Concentration Raw Semen (Million/ml)')
    total_number_of_straw_printed = fields.Float(string='Total Number of Straw Printed',
                                                 compute='_compute_total_number_of_straw_printed', store=True)
    total_number_of_processing_unit_expected_straw_qty = fields.Float(string='Total Number of Processing Unit Expected '
                                                                             'Straw Qty',
                                                                      compute='_compute_total_number_of_processing_unit_expected_straw_qty',
                                                                      store=True)
    first_ejaculation_status = fields.Selection([('draft', 'Draft'), ('done', 'Done'), ('cancel', 'Cancel')],
                                                string='First Ejaculation Status', tracking=True, default='draft',
                                                compute='_compute_first_ejaculation_status', store=True)
    second_ejaculation_status = fields.Selection([('draft', 'Draft'), ('done', 'Done'), ('cancel', 'Cancel')],
                                                 string='Second Ejaculation Status', tracking=True, default='draft',
                                                 compute='_compute_second_ejaculation_status', store=True)
    mo_cancel_reason = fields.Char(string='MO Cancel Reason', tracking=True)

    @api.depends('concentration_raw_semen','raw_semen_motility','after_dilution_motility')
    def _compute_first_ejaculation_status(self):
        for rec in self:
            if rec.concentration_raw_semen or rec.raw_semen_motility or rec.after_dilution_motility:
                if rec.concentration_raw_semen < 500 or rec.raw_semen_motility < 70 or rec.after_dilution_motility < 70:
                    rec.first_ejaculation_status = 'cancel'
                else:
                    rec.first_ejaculation_status = 'done'

    @api.depends('second_concentration_raw_semen','second_raw_semen_motility','second_after_dilution_motility')
    def _compute_second_ejaculation_status(self):
        for rec in self:
            if rec.second_concentration_raw_semen or rec.second_raw_semen_motility or rec.second_after_dilution_motility:
                if rec.second_concentration_raw_semen < 500 or rec.second_raw_semen_motility < 70 or rec.second_after_dilution_motility < 70:
                    rec.second_ejaculation_status = 'cancel'
                else:
                    rec.second_ejaculation_status = 'done'

    # @api.onchange('concentration_raw_semen')
    # def _onchange_concentration_raw_semen(self):
    #     for rec in self:
    #         if rec.concentration_raw_semen and rec.concentration_raw_semen < 500:
    #             rec.first_ejaculation_status = 'cancel'
    #         else:
    #             rec.first_ejaculation_status = 'done'

    # @api.onchange('second_concentration_raw_semen')
    # def _onchange_second_concentration_raw_semen(self):
    #     for rec in self:
    #         if rec.second_concentration_raw_semen and rec.second_concentration_raw_semen < 500:
    #             rec.second_ejaculation_status = 'cancel'
    #         else:
    #             rec.second_ejaculation_status = 'done'

    @api.constrains('raw_semen_motility')
    def _check_raw_semen_motility(self):
        for rec in self:
            if rec.raw_semen_motility and rec.raw_semen_motility > 100:
                raise UserError(_('Raw Semen Motility should be less than or equal to 100!'))

    @api.constrains('second_raw_semen_motility')
    def _check_second_raw_semen_motility(self):
        for rec in self:
            if rec.second_raw_semen_motility and rec.second_raw_semen_motility > 100:
                raise UserError(_('Second Raw Semen Motility should be less than or equal to 100!'))

    @api.onchange('raw_semen_motility')
    def _onchange_raw_semen_motility(self):
        for rec in self:
            if rec.raw_semen_motility and rec.raw_semen_motility < 70:
                rec.processing_unit_expected_straw_qty = 0
                rec.raw_semen_intensity = '3'
                # rec.first_ejaculation_status = 'cancel'
            elif rec.raw_semen_motility and rec.raw_semen_motility in range(70, 80):
                rec.raw_semen_intensity = '4'
                # rec.first_ejaculation_status = 'done'
            elif rec.raw_semen_motility and rec.raw_semen_motility > 80:
                rec.raw_semen_intensity = '5'
                # rec.first_ejaculation_status = 'done'

    @api.onchange('second_raw_semen_motility')
    def _onchange_second_raw_semen_motility(self):
        for rec in self:
            if rec.second_raw_semen_motility and rec.second_raw_semen_motility < 70:
                rec.processing_unit_expected_straw_qty_two = 0
                rec.second_raw_semen_intensity = '3'
                # rec.second_ejaculation_status = 'cancel'
            elif rec.second_raw_semen_motility and rec.second_raw_semen_motility in range(70, 80):
                rec.second_raw_semen_intensity = '4'
                # rec.second_ejaculation_status = 'done'
            elif rec.second_raw_semen_motility and rec.second_raw_semen_motility > 80:
                rec.second_raw_semen_intensity = '5'
                # rec.second_ejaculation_status = 'done'

    @api.depends('diluter_added', 'first_ejaculation_qty')
    def _compute_semen_diluter_qty(self):
        for production in self:
            if production.diluter_added or production.first_ejaculation_qty:
                production.semen_diluter_qty = production.diluter_added + production.first_ejaculation_qty

    @api.depends('second_diluter_added', 'second_ejaculation_qty')
    def _compute_second_semen_diluter_qty(self):
        for production in self:
            if production.second_diluter_added or production.second_ejaculation_qty:
                production.second_semen_diluter_qty = production.second_diluter_added + production.second_ejaculation_qty

    @api.constrains('after_dilution_motility')
    def _check_after_dilution_motility(self):
        for rec in self:
            if rec.after_dilution_motility and rec.after_dilution_motility > 100:
                raise UserError(_('After Dilution Motility should be less than or equal to 100!'))

    @api.constrains('second_after_dilution_motility')
    def _check_second_after_dilution_motility(self):
        for rec in self:
            if rec.second_after_dilution_motility and rec.second_after_dilution_motility > 100:
                raise UserError(_('Second After Dilution Motility should be less than or equal to 100!'))

    @api.onchange('after_dilution_motility')
    def _onchange_after_dilution_motility(self):
        for rec in self:
            if rec.after_dilution_motility and rec.after_dilution_motility < 70:
                rec.after_dilution_intensity = '3'
                # rec.first_ejaculation_status = 'cancel'
            elif rec.after_dilution_motility and rec.after_dilution_motility in range(70, 80):
                rec.after_dilution_intensity = '4'
                # rec.first_ejaculation_status = 'done'
            elif rec.after_dilution_motility and rec.after_dilution_motility > 80:
                rec.after_dilution_intensity = '5'
                # rec.first_ejaculation_status = 'done'

    @api.onchange('second_after_dilution_motility')
    def _onchange_second_after_dilution_motility(self):
        for rec in self:
            if rec.second_after_dilution_motility and rec.second_after_dilution_motility < 70:
                rec.second_after_dilution_intensity = '3'
                # rec.second_ejaculation_status = 'cancel'
            elif rec.second_after_dilution_motility and rec.second_after_dilution_motility in range(70, 80):
                rec.second_after_dilution_intensity = '4'
                # rec.second_ejaculation_status = 'done'
            elif rec.second_after_dilution_motility and rec.second_after_dilution_motility > 80:
                rec.second_after_dilution_intensity = '5'
                # rec.second_ejaculation_status = 'done'

    # @api.constrains('raw_semen_motility', 'after_dilution_motility', 'concentration_raw_semen')
    # def _check_motility_concentration(self):
    #     for rec in self:
    #         if rec.raw_semen_motility and rec.after_dilution_motility and rec.concentration_raw_semen:
    #             if rec.raw_semen_motility < 70 and rec.after_dilution_motility < 70 and rec.concentration_raw_semen < 500:
    #                 raise UserError(_('Please ensure the values of Raw Semen Motility, After Dilution Motility and Concentration Raw Semen!'))

    # @api.constrains('second_raw_semen_motility', 'second_after_dilution_motility', 'second_concentration_raw_semen')
    # def _check_second_motility_concentration(self):
    #     for rec in self:
    #         if rec.second_raw_semen_motility and rec.second_after_dilution_motility and rec.second_concentration_raw_semen:
    #             if rec.second_raw_semen_motility < 70 and rec.second_after_dilution_motility < 70 and rec.second_concentration_raw_semen < 500:
    #                 raise UserError(_('Please ensure the values of Second Raw Semen Motility, Second After Dilution Motility and Second Concentration Raw Semen!'))

    @api.depends('processing_unit_expected_straw_qty', 'processing_unit_expected_straw_qty_two')
    def _compute_total_number_of_processing_unit_expected_straw_qty(self):
        for production in self:
            production.total_number_of_processing_unit_expected_straw_qty = production.processing_unit_expected_straw_qty + production.processing_unit_expected_straw_qty_two

    @api.depends('number_of_straw_printed', 'second_number_of_straw_printed',
                 'first_ejaculation_status', 'second_ejaculation_status')
    def _compute_total_number_of_straw_printed(self):
        for production in self:
            total_number_of_straw_printed = 0

            if production.first_ejaculation_status != 'cancel':
                total_number_of_straw_printed += production.number_of_straw_printed

            if production.second_ejaculation_status != 'cancel':
                total_number_of_straw_printed += production.second_number_of_straw_printed

            production.total_number_of_straw_printed = total_number_of_straw_printed

    @api.depends('group_id', 'breed_id')
    def _compute_animal_domain_ids(self):
        for production in self:
            if production.group_id and production.breed_id:
                # Filter animals based on the group and breed
                animals = production.group_id.animal_ids.filtered(lambda a: a.breed_id == production.breed_id)
                production.animal_domain_ids = animals
            else:
                # If either group_id or breed_id is not set, clear the animal domain
                production.animal_domain_ids = False

    @api.depends('group_id')
    def _compute_breed_domain_ids(self):
        for production in self:
            # If a group is selected
            if production.group_id:
                # Get the breeds from the animals in the group
                breeds = production.group_id.animal_ids.mapped('breed_id')
                # Set the domain based on these breeds
                production.breed_domain_ids = breeds
            else:
                # If no group is selected, clear the breed domain
                production.breed_domain_ids = False

    @api.depends('company_id', 'bom_id', 'bull_station_id')
    def _compute_picking_type_id(self):
        res = super(MrpProductionStraw, self)._compute_picking_type_id()

        # Add your logic for bull_station_id
        for mo in self:
            if mo.bull_station_id and mo.bull_station_id.warehouse_id:
                domain = [
                    ('code', '=', 'mrp_operation'),
                    ('warehouse_id', '=', mo.bull_station_id.warehouse_id.id),
                ]
                picking_type = self.env['stock.picking.type'].search(domain, limit=1)

                if picking_type:
                    mo.picking_type_id = picking_type.id
                else:
                    # Fallback to existing logic if no picking type found
                    mo.picking_type_id = False

        return res

    @api.depends('animal_id', 'production_type')
    def _compute_straw_product_domain_ids(self):
        for rec in self:
            if rec.production_type == 'semen_straw':
                if rec.animal_id:
                    rec.straw_product_domain_ids = self.env['animal.profile'].sudo().search(
                        [('straw_product_id', '=', rec.animal_id.straw_product_id.id)]).straw_product_id
                else:
                    rec.straw_product_domain_ids = self.env['product.product'].sudo().search(
                        [('is_eligible_jss', '=', True)])
            else:
                rec.straw_product_domain_ids = self.env['product.product'].sudo().search(
                    [('type', 'in', ('product', 'consu')), ('is_eligible_jss', '=', False)])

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
            if not rec.total_number_of_straw_printed:
                raise UserError(_('Total Number of Straw Printed is not given!'))
            if rec.state == 'semen_collection':
                rec.state = 'processing_unit'

    def check_filling_sealing_quality(self):
        self.ensure_one()  # Ensure this method is called on a single record
        existing_qc = self.check_ids.filtered(lambda check: check.qc_type == 'filling_sealing_qc')
        if existing_qc:
            raise UserError(_("There is already a Filling and Sealing QC existing. Please work on that!"))
        qc_type = 'filling_sealing_qc'
        quality_check_obj = self.env['quality.check']
        team_id = self.env['quality.alert.team'].sudo().search([], limit=1).id
        test_type = self.env['quality.point.test_type'].sudo().search([('technical_name', '=', 'passfail')], limit=1).id

        # Create the Quality Check form with the required default values
        quality_check = quality_check_obj.sudo().create({
            'qc_type': qc_type,
            'animal_id': self.animal_id.id,
            'production_id': self.id,  # Link to this manufacturing order
            'measure_on': 'operation',  # Assuming 'operation' is the correct measure_on value
            'team_id': team_id,
            'test_type_id': test_type,
            'date_of_filling_sealing_qc': fields.Date.context_today(self),
            'processing_unit_expected_qty': self.total_number_of_straw_printed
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

    def check_motility_intensity(self):
        self.ensure_one()
        existing_qc = self.check_ids.filtered(lambda check: check.qc_type == 'motility_qc')
        if existing_qc:
            raise UserError(_("There is already a Motility and Intensity check existing. Please work on that!"))
        qc_type = 'motility_qc'
        quality_check_obj = self.env['quality.check']
        team_id = self.env['quality.alert.team'].sudo().search([], limit=1).id
        test_type = self.env['quality.point.test_type'].sudo().search([('technical_name', '=', 'passfail')], limit=1).id

        # Create the Quality Check form with the required default values
        quality_check = quality_check_obj.sudo().create({
            'qc_type': qc_type,
            'animal_id': self.animal_id.id,
            'production_id': self.id,  # Link to this manufacturing order
            'measure_on': 'operation',  # Assuming 'operation' is the correct measure_on value
            'team_id': team_id,
            'test_type_id': test_type,
            'filling_sealing_qty_for_motility': self.filling_sealing_printing_final_qty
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

    @api.depends('state', 'product_qty', 'qty_producing')
    def _compute_show_produce(self):
        for production in self:
            state_ok = production.production_type == 'semen_straw' and production.state in \
                       ('processing_unit_mi', 'to_close') or production.production_type == 'other' \
                       and production.state in ('confirmed', 'progress', 'to_close')
            qty_none_or_all = production.qty_producing in (0, production.product_qty)
            production.show_produce_all = state_ok and qty_none_or_all
            production.show_produce = state_ok and not qty_none_or_all

    @api.onchange('animal_id')
    def _onchange_animal_id(self):
        for rec in self:
            if rec.animal_id and rec.animal_id.animal_type != 'buck':
                    rec.lot_producing_id = rec.animal_id.production_lot_id.id

    @api.onchange('total_number_of_straw_printed')
    def _onchange_total_number_of_straw_printed(self):
        for rec in self:
            if rec.total_number_of_straw_printed:
                total_number_of_straw_printed = rec.total_number_of_straw_printed
                self.env['change.production.qty'].sudo().with_context(skip_activity=True).create({
                    'mo_id': rec._origin.id,
                    'product_qty': total_number_of_straw_printed
                }).change_prod_qty()

    def button_semen_collection_one(self):
        for rec in self:
            rec.state = 'semen_collection_one'

    def button_semen_collection_two(self):
        for rec in self:
            if rec.state == 'semen_collection_one':
                rec.state = 'semen_collection_two'

    def write(self, vals):
        res = super().write(vals)
        for rec in self:
            if rec.first_ejaculation_status == 'cancel' and rec.second_ejaculation_status == 'cancel':
                rec.action_cancel()

        return res

    @api.depends('picking_type_id', 'bull_station_id', 'production_type')
    def _compute_locations(self):
        # Call the base method to preserve default behavior
        super(MrpProductionStraw, self)._compute_locations()

        for production in self:
            if production.production_type == 'semen_straw':
                if production.bull_station_id and production.bull_station_id.warehouse_id:
                    lab_location = production.bull_station_id.warehouse_id.lab_location_id
                    production.location_src_id = lab_location.id
                    production.location_dest_id = lab_location.id


class MrpBomLine(models.Model):
    _inherit = 'mrp.bom.line'

    product_qty = fields.Float(
        'Quantity', default=1.0,
        digits=(16, 10), required=True)


class StockMove(models.Model):
    _inherit = 'stock.move'

    quantity = fields.Float('Quantity', compute='_compute_quantity', digits=0, inverse='_set_quantity',
                            store=True)
    product_uom_qty = fields.Float(
        'Demand',
        digits=0,
        default=0, required=True,
        help="This is the quantity of product that is planned to be moved."
             "Lowering this quantity does not generate a backorder."
             "Changing this quantity on assigned moves affects "
             "the product reservation, and should be done with care.")

