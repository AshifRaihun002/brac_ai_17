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

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('animal.breeding') or 'New'
        result = super(AnimalBreeding, self).create(vals)
        return result

    def button_create_calf(self):
        for record in self:
            if not record.animal_id.bull_station_id:
                raise UserError(_('Please select Bull Station.'))
            if not record.animal_id.breed_id:
                raise UserError(_('Please select Breed.'))

            # Get the current year and breed name
            current_year = fields.Date.today().strftime('%y')
            breed_name = record.animal_id.breed_id.name[
                         :3].upper() if record.animal_id.breed_id else ''  # Use first 3 letters of breed name

            # Generate a random sequence
            random_sequence = self.env['ir.sequence'].next_by_code('animal.profile.calf') or '000'

            # Construct the calf sequence name
            calf_sequence = f"B{current_year}{breed_name}{random_sequence}"

            # Create a new animal profile for the calf
            calf_values = {
                'name': calf_sequence,
                'date_of_birth': fields.Date.today(),
                'breed_id': record.animal_id.breed_id.id,
                'bull_station_id': record.animal_id.bull_station_id.id,
                'animal_type': 'calf',  # Set animal_type to 'calf'
                'dam_id': f"{record.animal_id.name}-{record.animal_id.animal_name}",
                'type': 'in_situ',  # Automatically set to in-situ
            }
            calf = self.env['animal.profile'].sudo().create(calf_values)
            self.write({'calf_animal_id': calf.id})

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
                }
                self.env['account.asset'].sudo().create(asset_values)
            else:
                raise UserError(_('There is no asset model linked to the animal profile!!'))

        return True
