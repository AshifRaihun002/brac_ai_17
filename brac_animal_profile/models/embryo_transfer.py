from odoo import api, fields, models, _
from odoo.exceptions import UserError


class EmbryoTransferGroup(models.Model):
    _name = 'embryo.transfer.group'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Embryo Transfer Group'

    name = fields.Char(string='Group Name', required=True, tracking=True)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    line_ids = fields.One2many('embryo.transfer.group.line', 'group_id')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'The name must be unique!')
    ]


class EmbryoTransferGroupLine(models.Model):
    _name = 'embryo.transfer.group.line'
    _description = 'Lines of Embryo Transfer Group'

    bull_mother_id = fields.Many2one('animal.profile', string='Bull Mother',
                                     domain="[('bull_station_id', '=', parent.bull_station_id), ('animal_type', '=', 'bull_mother')]")
    breed_id = fields.Many2one('animal.breed', related='bull_mother_id.breed_id')
    heat_sync_protocol_id = fields.Many2one('heat.sync.protocol', string="Heat Sync Protocol")
    remarks = fields.Text(string='Remarks')
    group_id = fields.Many2one('embryo.transfer.group')


class EmbryoTransfer(models.Model):
    _name = 'embryo.transfer'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Embryo Transfer'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True, tracking=True)
    protocol_id = fields.Many2one('heat.sync.protocol', string="Heat Sync Protocol", required=True, tracking=True)
    group_id = fields.Many2one('embryo.transfer.group', string="Group", tracking=True, domain="[('bull_station_id', '=', bull_station_id)]")
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True, tracking=True,
                                domain="[('bull_station_id', '=', bull_station_id), ('animal_type', '=', 'bull_mother'), ('id', 'in', group_animal_ids), ('state', '=', 'breeding')]")
    animal_state = fields.Selection(related='animal_id.state', string='Current Stage of the Animal')
    attachment = fields.Binary(string="Attachment", help="Upload a file, document, or picture")
    remarks = fields.Text(string="Remarks")
    embryo_transfer_line_ids = fields.One2many('embryo.transfer.line', 'embryo_transfer_id',
                                               string="Embryo Transfer Line")
    calf_animal_id = fields.Many2one('animal.profile', string="Calf Animal", readonly=True)
    calf_animal_ids = fields.One2many('animal.profile', 'embryo_transfer_id',
                                      string="Calf Animal")
    calf_count = fields.Integer(compute='_compute_calf_count', store=True, string="Calf Count")

    group_animal_ids = fields.Many2many('animal.profile', compute='_compute_group_animals')

    @api.depends('calf_animal_ids')
    def _compute_calf_count(self):
        for record in self:
            record.calf_count = len(record.calf_animal_ids)

    def action_view_calves(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Calves'),
            'view_mode': 'tree,form',
            'res_model': 'animal.profile',
            'domain': [('embryo_transfer_id', '=', self.id)],  # Filter by this specific breeding ID
            'context': {'create': False},
        }

    @api.depends('group_id')
    def _compute_group_animals(self):
        for record in self:
            if record.group_id:
                record.group_animal_ids = self.env['embryo.transfer.group.line'].sudo().search(
                    [('group_id', '=', record.group_id.id)]).mapped('bull_mother_id')
            else:
                record.group_animal_ids = self.env['animal.profile'].sudo().search([])

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("embryo.transfer")
        values['name'] = sequence

        res = super(EmbryoTransfer, self).create(values)
        return res

    def button_create_calf(self):
        for record in self:
            if record.calf_animal_id:
                raise UserError(_('Calf already created!'))

            delivery_lines = record.embryo_transfer_line_ids.filtered(
                lambda line: line.type == 'delivery' and line.actual_delivery_date)
            if not delivery_lines:
                raise UserError(_('No delivery task found in Breeding Lines!'))
            actual_delivery_date = delivery_lines[-1].actual_delivery_date
            number_of_calves = delivery_lines[-1].number_of_calves

            if not actual_delivery_date:
                raise UserError(_('Please provide the actual delivery date for the delivery task!'))
            calf_date_of_birth = actual_delivery_date

            if not record.animal_id.bull_station_id:
                raise UserError(_('Please select Bull Mothers Bull Station!'))
            if not record.animal_id.breed_id:
                raise UserError(_('Please select Bull Mothers Breed!'))
            if not record.animal_id.shed_id:
                raise UserError(_('Please select Bull Mothers Shed!'))
            if not record.animal_id.animal_category:
                raise UserError(_('Please select Bull Mothers Category!'))
            if not record.animal_id.blood_percentage_id:
                raise UserError(_('Please select Bull Mothers Blood Percentage!'))

            for i in range(number_of_calves):
                current_year = fields.Date.today().strftime('%y')
                breed_name = record.animal_id.breed_id.name[
                             :3].upper() if record.animal_id.breed_id else ''  # Use first 3 letters of breed name

                # Generate a random sequence
                random_sequence = self.env['ir.sequence'].next_by_code('animal.profile.calf') or '000'

                # Construct the calf sequence name
                calf_sequence = f"B{current_year}-{breed_name}-{random_sequence}-ET"

                # Create a new animal profile for the calf
                calf_values = {
                    'name': calf_sequence,
                    'date_of_birth': calf_date_of_birth,
                    'breed_id': record.animal_id.breed_id.id,
                    'blood_percentage_id': record.animal_id.blood_percentage_id.id,
                    'bull_station_id': record.animal_id.bull_station_id.id,
                    'shed_id': record.animal_id.shed_id.id,
                    'animal_type': 'calf',  # Set animal_type to 'calf'
                    'animal_category': record.animal_id.animal_category,
                    'type': 'in_situ',  # Automatically set to in-situ
                    'embryo_transfer_id': record.id
                }
                calf = self.env['animal.profile'].sudo().create(calf_values)

                # Check if there is a product linked to the animal profile
                if record.animal_id.product_id:
                    # Create a new lot
                    lot_values = {
                        'name': calf_sequence,  # Use the calf sequence as the lot name
                        'product_id': record.animal_id.product_id.id,
                    }
                    lot = self.env['stock.lot'].sudo().create(lot_values)

                    # Create a new stock quant linked to the newly created lot
                    quant_values = {
                        'product_id': record.animal_id.product_id.id,
                        'location_id': record.animal_id.bull_station_id.warehouse_id.lot_stock_id.id,
                        'quantity': 1,
                        'lot_id': lot.id,  # Link to the newly created lot
                    }
                    self.env['stock.quant'].sudo().create(quant_values)

                    # Link the created lot with the new calf profile
                    calf.lot_id = lot.id
                    calf.product_id = record.animal_id.product_id.id

                elif not record.animal_id.product_id:
                    raise UserError(_('There is no product linked to the animal profile!!'))

                asset_model = self.env['ir.config_parameter'].sudo().get_param('brac_animal_profile.asset_model_id')
                if asset_model:
                    asset_model = self.env['account.asset'].sudo().browse(int(asset_model))

                    asset_values = {
                        'name': calf.name,
                        'model_id': asset_model.id,
                        'original_value': 1,
                        'account_depreciation_id': asset_model.account_depreciation_id.id,
                        'account_depreciation_expense_id': asset_model.account_depreciation_expense_id.id,
                        'method_number': asset_model.method_number,
                        'method': asset_model.method,
                        'prorata_computation_type': asset_model.prorata_computation_type,
                        'state': 'draft',
                        'analytic_distribution': {self.bull_station_id.analytic_account_id.id: 100},
                        'asset_location_id': self.bull_station_id.warehouse_id.id
                    }
                    self.env['account.asset'].sudo().create(asset_values)
                else:
                    raise UserError(_('There is no asset model linked to the animal profile!!'))

                lactation_start_date = fields.Date.context_today(self)
                self.env['animal.stage.change'].sudo().with_context(default_animal_id=record.animal_id.id).create({
                    'animal_id': record.animal_id.id,
                    'stage': 'lactating',
                    'lactation_start_date': lactation_start_date,
                }).sudo().button_confirm()

        return True
