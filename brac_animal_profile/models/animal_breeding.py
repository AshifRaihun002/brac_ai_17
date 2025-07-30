from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AnimalBreeding(models.Model):
    _name = 'animal.breeding'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Animal Breeding'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    animal_id = fields.Many2one('animal.profile', string="Animal", required=True, help="Animal of the Breed",
                                tracking=True)
    animal_name = fields.Char(related="animal_id.animal_name", string="Bull Mother Name")
    breeding_line_ids = fields.One2many('breeding.line', 'breeding_id', string="Breeding Line")
    calf_animal_id = fields.Many2one('animal.profile', string="Calf Animal")
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    mark_as_repeat_breeder = fields.Boolean(string="Mark as Repeat Breeder")
    calf_count = fields.Integer(string="Calf Count", compute='_compute_calf_count', store=True)
    calf_animal_ids = fields.One2many('animal.profile', 'breeding_id', string="Calves")
    pregnancy_day_count = fields.Integer(string="Pregnancy Day Count", help="Pregnancy Day Count",
                                         compute='_compute_pregnancy_day_count')
    state = fields.Selection([('draft', 'Draft'), ('in_progress', 'In Progress'), ('done', 'Done')],
                             string="Status", default='draft', compute='_compute_state', store=True)

    @api.depends('breeding_line_ids', 'calf_count')
    def _compute_state(self):
        for record in self:
            if record.breeding_line_ids and record.calf_count == 0:
                record.state = 'in_progress'
            elif record.breeding_line_ids and record.calf_count > 0:
                record.state = 'done'
            else:
                record.state = 'draft'

    def update_sire_and_dam_info(self, calf, sire_id, dam_id):
        """
        Updates sire and dam-related fields for the given calf.
        :param calf: The animal.profile record representing the calf.
        :param sire_id: The sire (bull) animal.profile record.
        :param dam_id: The dam (mother) animal.profile record.
        """
        if sire_id:
            calf.sire_name = sire_id.animal_name
            calf.sire_breed_id = sire_id.breed_id.id if sire_id.breed_id else False
            calf.sire_blood_percentage_id = sire_id.blood_percentage_id.id if sire_id.blood_percentage_id else False
            calf.sire_source = sire_id.type
            calf.sire_coat_color = sire_id.animal_coat_color

        if dam_id:
            calf.dam_name = dam_id.animal_name
            calf.dam_breed_id = dam_id.breed_id.id if dam_id.breed_id else False
            calf.dam_blood_percentage_id = dam_id.blood_percentage_id.id if dam_id.blood_percentage_id else False
            calf.dam_source = dam_id.type
            calf.dam_coat_color = dam_id.animal_coat_color

    @api.depends('breeding_line_ids')
    def _compute_pregnancy_day_count(self):
        for record in self:
            # Find the first breeding line with pregnancy result 'positive' for this animal
            positive_line = self.env['breeding.line'].search([
                ('breeding_id', '=', record.id),
                ('pregnancy_result', '=', 'positive')
            ], order='date', limit=1)

            if positive_line:
                # Calculate the number of days from the positive pregnancy date to today
                pregnancy_date = positive_line.date
                today = fields.Date.today()
                record.pregnancy_day_count = (today - pregnancy_date.date()).days  # Day difference
            else:
                record.pregnancy_day_count = 0  # If no positive pregnancy result, set to 0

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
            'domain': [('breeding_id', '=', self.id)],  # Filter by this specific breeding ID
            'context': {'create': False},
        }

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('animal.breeding') or 'New'
        result = super(AnimalBreeding, self).create(vals)
        return result

    def button_create_calf(self):
        for record in self:
            if record.calf_animal_id:
                raise UserError(_('Calf already created!'))

            delivery_lines = record.breeding_line_ids.filtered(lambda line: line.type == 'delivery' and line.actual_delivery_date)
            if not delivery_lines:
                raise UserError(_('No delivery task found in Breeding Lines!'))

            actual_delivery_date = delivery_lines[-1].actual_delivery_date
            gender = delivery_lines[-1].gender
            weight = delivery_lines[-1].birth_weight
            number_of_calves = delivery_lines[-1].number_of_calves

            if not gender or not weight:
                raise UserError(_('Please specify the gender and weight for the calf in the breeding line!'))

            if not actual_delivery_date:
                raise UserError(_('Please provide the actual delivery date for the delivery task!'))
            calf_date_of_birth = actual_delivery_date

            bull_lines = record.breeding_line_ids.filtered(lambda line: line.bull_id)
            if bull_lines:
                latest_bull_line = bull_lines.sorted('date', reverse=True)[0]
                sire_id = latest_bull_line.bull_id
            else:
                sire_id = False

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
                calf_sequence = f"B{current_year}-{breed_name}-{random_sequence}"

                # Create a new animal profile for the calf
                calf_values = {
                    'name': calf_sequence,
                    'date_of_birth': calf_date_of_birth,
                    'breed_id': record.animal_id.breed_id.id,
                    'bull_station_id': record.animal_id.bull_station_id.id,
                    'shed_id': record.animal_id.shed_id.id,
                    'animal_type': 'calf',  # Set animal_type to 'calf'
                    'dam_id': f"{record.animal_id.name}-{record.animal_id.animal_name}",
                    'sire_id': f"{sire_id.name}-{sire_id.animal_name}" if sire_id else '',
                    'animal_profile_sire_id': sire_id.id if sire_id else False,
                    'animal_profile_dam_id': record.animal_id.id,
                    'animal_category': record.animal_id.animal_category,
                    'type': 'in_situ',  # Automatically set to in-situ
                    'gender': gender,
                    'dob_weight': weight,
                    'breeding_id': record.id,
                }

                calf = self.env['animal.profile'].sudo().create(calf_values)
                self.update_sire_and_dam_info(calf, sire_id, record.animal_id)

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

                asset_model = calf.breed_id.asset_model_id
                if asset_model:
                    # asset_model = self.env['account.asset'].sudo().browse(int(asset_model))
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
                    raise UserError(_('There is no asset model linked to the breed!!'))

                    # Call the StageChangeWizard to change animal state to lactating
                lactation_start_date = fields.Date.context_today(self)
                self.env['animal.stage.change'].sudo().with_context(default_animal_id=record.animal_id.id).create({
                    'animal_id': record.animal_id.id,
                    'stage': 'lactating',
                    'lactation_start_date': lactation_start_date,
                }).sudo().button_confirm()

            return True
