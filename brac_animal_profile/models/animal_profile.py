from odoo import models, fields, api, _
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta
from odoo.exceptions import UserError


class AnimalProfile(models.Model):
    _name = 'animal.profile'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Animal Profile'
    _rec_names_search = ['animal_name', 'name', 'bs_animal_id']

    name = fields.Char(string="Animal ID", default='New', required=True, copy=False, tracking=True)
    animal_image = fields.Binary(string="Image", help="Upload a file, document, or picture")
    bs_animal_id = fields.Char(string='Bull Station ID', tracking=True, help='ID of the Animal at Bull Station')
    state = fields.Selection([('quarantine', 'Quarantine'),
                              ('rearing', 'Rearing'),
                              ('trial', 'Trial'),
                              ('production', 'Production'),
                              ('breeding', 'Breeding'),
                              ('pregnant', 'Pregnant'),
                              ('dry', 'Dry'),
                              ('lactating', 'Lactating'),
                              ('isolation', 'Isolation'),
                              ('culling', 'Culling'),
                              ], string="State", tracking=True)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    animal_name = fields.Char(string="Name", help="Name of the Animal", tracking=True)
    animal_coat_color = fields.Char(string="Coat Color", help="Coat Color of the Animal", tracking=True)
    breed_id = fields.Many2one('animal.breed', string="Breed", tracking=True, help="Breed of the Animal")
    shed_id = fields.Many2one('animal.shed', string="Shed", help="Shed of the Animal", tracking=True)
    species_id = fields.Many2one('animal.species', string="Species", help="Species of the Animal", tracking=True)
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", help="Bull Station of the Animal")
    date_of_birth = fields.Date(string="Date of Birth", tracking=True, required=True)
    dob_weight = fields.Float(string="DOB Weight", help="DOB Weight of the Animal", tracking=True)
    age = fields.Float(string="Age (In Years)", compute="_compute_animal_age", help="Age of the Animal")
    gender = fields.Selection([('male', 'Male'), ('female', 'Female')], string="Gender", tracking=True,
                              help="Gender of the Animal")
    blood_percentage_id = fields.Many2one('blood.percentage', string="Genotype / Blood Level",
                                          help="Blood Percentage of the Animal", tracking=True)

    sire_id = fields.Char(string="Sire ID", help="Sire of the Animal", tracking=True)
    sire_name = fields.Char(string="Sire Name", help="Sire Name of the animal", tracking=True)
    sire_breed_id = fields.Many2one('animal.breed', string="Sire Breed", tracking=True, help="Breed of the Sire")
    sire_blood_percentage_id = fields.Many2one('blood.percentage', string="Genotype / Blood Level",
                                               help="Blood Percentage of the Sire", tracking=True)
    sire_source = fields.Selection([('ex_situ', 'Ex-Situ'), ('in_situ', 'In-Situ')], string='Sire Source',
                                   tracking=True)
    sire_source_txt = fields.Text(string='Sire Source Reference', tracking=True)
    sire_coat_color = fields.Char(string='Sire Coat Color', tracking=True)
    sire_tpi = fields.Char(string='Sire TPI', tracking=True)
    sire_pta_milk = fields.Char(string='Sire PTA Milk', tracking=True)
    sire_fertility_index = fields.Char(string='Sire Fertility Index', tracking=True)
    sire_daughter_fertility_index = fields.Char(string='Sire Daughter Fertility Index', tracking=True)
    sire_flc = fields.Char(string='Sire FLC', tracking=True)
    sire_pta_type = fields.Char(string='Sire PTA Type', tracking=True)
    sire_beta_casein = fields.Char(string='Sire Beta Casein', tracking=True)

    dam_id = fields.Char(string="Dam ID", help="Dam of the Animal", tracking=True)
    dam_name = fields.Char(string="Dam Name", help="Dam Name of the Animal", tracking=True)
    dam_breed_id = fields.Many2one('animal.breed', string="Dam Breed", tracking=True, help="Breed of the Dam")
    dam_blood_percentage_id = fields.Many2one('blood.percentage', string="Dam Genotype / Blood Level",
                                              help="Blood Percentage of the Dam", tracking=True)
    dam_source = fields.Selection([('ex_situ', 'Ex-Situ'), ('in_situ', 'In-Situ')], string='Dam Sou',
                                   tracking=True)
    dam_source_txt = fields.Text(string='Dam Source', tracking=True)
    dam_coat_color = fields.Char(string='Dam Coat Color', tracking=True)
    dam_tpi = fields.Char(string='Dam TPI', tracking=True)
    dam_milk_yield = fields.Char(string='Dam Milk Yield', tracking=True)
    dam_pta_milk = fields.Char(string='Dam PTA Milk', tracking=True)
    dam_fat = fields.Char(string='Dam Fat(%)', tracking=True)
    dam_protein = fields.Char(string='Dam Protein(%)', tracking=True)
    dam_scs = fields.Char(string='Dam SCS', tracking=True)
    dam_pl = fields.Char(string='Dam PL', tracking=True)
    dam_fertility_index = fields.Char(string='Dam Fertility Index', tracking=True)
    dam_flc = fields.Char(string='Dam FLC', tracking=True)
    dam_pta_type = fields.Char(string='Dam PTA Type', tracking=True)
    dam_beta_casein = fields.Char(string='Dam Beta Casein', tracking=True)
    dam_l1_milk_yield = fields.Char(string='Dam L1 Milk Yield', tracking=True)
    dam_l2_milk_yield = fields.Char(string='Dam L2 Milk Yield', tracking=True)
    dam_l3_milk_yield = fields.Char(string='Dam L3 Milk Yield', tracking=True)

    p_grand_sire_id = fields.Char(string="P Grand Sire", help="Paternal Grand Sire of the Animal",
                                  tracking=True)
    p_grand_sire_name = fields.Char(string="P Grand Sire Name", tracking=True)
    p_grand_sire_breed_id = fields.Many2one('animal.breed', string="P Grand Sire Breed", tracking=True)
    p_grand_sire_blood_percentage_id = fields.Many2one('blood.percentage', string="P Grand Sire Genotype / Blood Level",
                                                       tracking=True)
    p_grand_sire_source = fields.Selection([('ex_situ', 'Ex-Situ'), ('in_situ', 'In-Situ')],
                                           string='P Grand Sire Sou', tracking=True)
    p_grand_sire_source_txt = fields.Text(string='P Grand Sire Source', tracking=True)
    p_grand_sire_tpi = fields.Char(string="P Grand Sire TPI", tracking=True)
    p_grand_sire_pta_milk = fields.Char(string='P Grand Sire PTA Milk', tracking=True)
    p_grand_sire_fat = fields.Char(string='P Grand Sire Fat(%)', tracking=True)
    p_grand_sire_protein = fields.Char(string='P Grand Sire Protein(%)', tracking=True)
    p_grand_sire_scs = fields.Char(string='P Grand Sire SCS', tracking=True)
    p_grand_sire_pl = fields.Char(string='P Grand Sire PL', tracking=True)
    p_grand_sire_fertility_index = fields.Char(string='P Grand Sire Fertility Index', tracking=True)
    p_grand_sire_daughter_fertility_index = fields.Char(string='P Grand Sire Daughter Fertility Index', tracking=True)
    p_grand_sire_beta_casein = fields.Char(string='P Grand Sire Beta Casein', tracking=True)
    p_grand_sire_flc = fields.Char(string='P Grand Sire FLC', tracking=True)
    p_grand_sire_pta_type = fields.Char(string='P Grand Sire PTA Type', tracking=True)

    p_grand_dam_id = fields.Char(string="P Grand Dam", help="Paternal Grand Dam of the Animal",
                                 tracking=True)
    p_grand_dam_name = fields.Char(string="P Grand Dam Name", tracking=True)
    p_grand_dam_breed_id = fields.Many2one('animal.breed', string="P Grand Dam Breed", tracking=True)
    p_grand_dam_blood_percentage_id = fields.Many2one('blood.percentage', string="P Grand Dam Genotype / Blood Level",
                                                      tracking=True)
    p_grand_dam_source = fields.Selection([('ex_situ', 'Ex-Situ'), ('in_situ', 'In-Situ')],
                                          string='P Grand Dam Sou', tracking=True)
    p_grand_dam_source_txt = fields.Text(string='P Grand Dam Source', tracking=True)
    p_grand_dam_coat_color = fields.Char(string='P Grand Dam Coat Color', tracking=True)
    p_grand_dam_tpi = fields.Char(string='P Grand Dam TPI', tracking=True)
    p_grand_dam_milk_yield = fields.Char(string='P Grand Dam Milk Yield', tracking=True)
    p_grand_dam_pta_milk = fields.Char(string='P Grand Dam PTA Milk', tracking=True)
    p_grand_dam_fat = fields.Char(string='P Grand Dam Fat(%)', tracking=True)
    p_grand_dam_protein = fields.Char(string='P Grand Dam Protein(%)', tracking=True)
    p_grand_dam_scs = fields.Char(string='P Grand Dam SCS', tracking=True)
    p_grand_dam_pl = fields.Char(string='P Grand Dam PL', tracking=True)
    p_grand_dam_fertility_index = fields.Char(string='P Grand Dam Fertility Index', tracking=True)
    p_grand_dam_flc = fields.Char(string='P Grand Dam FLC', tracking=True)
    p_grand_dam_pta_type = fields.Char(string='P Grand Dam PTA Type', tracking=True)
    p_grand_dam_beta_casein = fields.Char(string='P Grand Dam Beta Casein', tracking=True)
    p_grand_dam_l1_milk_yield = fields.Char(string='P Grand Dam L1 Milk Yield', tracking=True)
    p_grand_dam_l2_milk_yield = fields.Char(string='P Grand Dam L2 Milk Yield', tracking=True)
    p_grand_dam_l3_milk_yield = fields.Char(string='P Grand Dam L3 Milk Yield', tracking=True)

    m_grand_sire_id = fields.Char(string="Maternal Grand Sire", help="Maternal Grand Sire of the Animal",
                                         tracking=True)
    m_grand_sire_name = fields.Char(string="M Grand Sire Name", tracking=True)
    m_grand_sire_breed_id = fields.Many2one('animal.breed', string="M Grand Sire Breed", tracking=True)
    m_grand_sire_blood_percentage_id = fields.Many2one('blood.percentage', string="M Grand Sire Genotype / Blood Level",
                                                       tracking=True)
    m_grand_sire_source = fields.Selection([('ex_situ', 'Ex-Situ'), ('in_situ', 'In-Situ')],
                                           string='M Grand Sire Sou', tracking=True)
    m_grand_sire_source_txt = fields.Text(string='M Grand Sire Source', tracking=True)
    m_grand_sire_tpi = fields.Char(string="M Grand Sire TPI", tracking=True)
    m_grand_sire_pta_milk = fields.Char(string='M Grand Sire PTA Milk', tracking=True)
    m_grand_sire_fat = fields.Char(string='M Grand Sire Fat(%)', tracking=True)
    m_grand_sire_protein = fields.Char(string='M Grand Sire Protein(%)', tracking=True)
    m_grand_sire_scs = fields.Char(string='M Grand Sire SCS', tracking=True)
    m_grand_sire_pl = fields.Char(string='M Grand Sire PL', tracking=True)
    m_grand_sire_fertility_index = fields.Char(string='M Grand Sire Fertility Index', tracking=True)
    m_grand_sire_daughter_fertility_index = fields.Char(string='M Grand Sire Daughter Fertility Index', tracking=True)
    m_grand_sire_beta_casein = fields.Char(string='M Grand Sire Beta Casein', tracking=True)
    m_grand_sire_flc = fields.Char(string='M Grand Sire FLC', tracking=True)
    m_grand_sire_pta_type = fields.Char(string='M Grand Sire PTA Type', tracking=True)

    m_grand_dam_id = fields.Char(string="M Grand Dam", help="Paternal Grand Dam of the Animal",
                                 tracking=True)
    m_grand_dam_name = fields.Char(string="M Grand Dam Name", tracking=True)
    m_grand_dam_breed_id = fields.Many2one('animal.breed', string="M Grand Dam Breed", tracking=True)
    m_grand_dam_blood_percentage_id = fields.Many2one('blood.percentage', string="M Grand Dam Genotype / Blood Level",
                                                      tracking=True)
    m_grand_dam_source = fields.Selection([('ex_situ', 'Ex-Situ'), ('in_situ', 'In-Situ')],
                                          string='M Grand Dam Sou', tracking=True)
    m_grand_dam_source_txt = fields.Text(string='M Grand Dam Source', tracking=True)
    m_grand_dam_coat_color = fields.Char(string='M Grand Dam Coat Color', tracking=True)
    m_grand_dam_tpi = fields.Char(string='M Grand Dam TPI', tracking=True)
    m_grand_dam_milk_yield = fields.Char(string='M Grand Dam Milk Yield', tracking=True)
    m_grand_dam_pta_milk = fields.Char(string='M Grand Dam PTA Milk', tracking=True)
    m_grand_dam_fat = fields.Char(string='M Grand Dam Fat(%)', tracking=True)
    m_grand_dam_protein = fields.Char(string='M Grand Dam Protein(%)', tracking=True)
    m_grand_dam_scs = fields.Char(string='M Grand Dam SCS', tracking=True)
    m_grand_dam_pl = fields.Char(string='M Grand Dam PL', tracking=True)
    m_grand_dam_fertility_index = fields.Char(string='M Grand Dam Fertility Index', tracking=True)
    m_grand_dam_flc = fields.Char(string='M Grand Dam FLC', tracking=True)
    m_grand_dam_pta_type = fields.Char(string='M Grand Dam PTA Type', tracking=True)
    m_grand_dam_beta_casein = fields.Char(string='M Grand Dam Beta Casein', tracking=True)
    m_grand_dam_l1_milk_yield = fields.Char(string='M Grand Dam L1 Milk Yield', tracking=True)
    m_grand_dam_l2_milk_yield = fields.Char(string='M Grand Dam L2 Milk Yield', tracking=True)
    m_grand_dam_l3_milk_yield = fields.Char(string='M Grand Dam L3 Milk Yield', tracking=True)

    calf_id = fields.Char(string="Calf", help="Calf ID of the Animal", tracking=True)
    mark_as_repeat_breeder = fields.Boolean(string="Mark as Repeat Breeder", help="Mark the bull as Repeat Breeder",
                                            tracking=True)
    purchase_order_id = fields.Many2one('purchase.order', string="Purchase Order Reference",
                                        help="Purchase Order of the Animal")
    purchase_date = fields.Date(string="Purchase Date", help="Purchase Date of the Animal",
                                compute="_compute_purchase_date")
    manual_purchase_date = fields.Date(string="Historical Purchase Date", help="Manual Purchase Date of the Animal")
    quarantine_start_date = fields.Date(string="Quarantine Start Date", help="Quarantine Start Date of the Animal",
                                        tracking=True)
    quarantine_end_date = fields.Date(string="Quarantine End Date", help="Quarantine End Date of the Animal",
                                      tracking=True)
    rearing_start_date = fields.Date(string="Rearing Start Date", help="Rearing Start Date of the Animal",
                                     tracking=True)
    transfer_to_regular_shed_date = fields.Date(string="Transfer to Regular Shed Date",
                                                help="Transfer to Regular Shed Date of the Animal", tracking=True)
    transfer_regular_shed_id = fields.Many2one('animal.shed', string="Transfer to Regular Shed No.",
                                               help="Regular Shed No. of the Animal",
                                               tracking=True)
    quarantine_height = fields.Float(string="Quarantine Height", help="Quarantine Height of the Animal")
    quarantine_bcs_score = fields.Selection([('2', '2'), ('2_5', '2.5'), ('3', '3'), ('3_5', '3.5'), ('4', '4'),
                                             ('4_5', '4.5'), ('5', '5')], string="BCS Score at quarantine",
                                            help="BCS Score at quarantine")
    quarantine_shed_id = fields.Many2one('animal.shed', string="Quarantine Shed",
                                         help="Quarantine Shed of the Animal", tracking=True)
    quarantine_remarks = fields.Text(string='Remarks', help="Remarks you want to add in Quarantine Stage")
    marked_as_bull = fields.Boolean(string="Mark as Bull", help="Mark the Animal as Bull", tracking=True)
    marked_as_heifer = fields.Boolean(string="Mark as Heifer", help="Mark the Animal as Heifer", tracking=True)
    animal_type = fields.Selection([('none', 'None'), ('bull', 'Bull'),
                                    ('bull_mother', 'Bull Mother'),
                                    ('calf', 'Calf'),
                                    ('calf_male', 'Calf Male'),
                                    ('calf_female', 'Calf Female'),
                                    ('heifer', 'Heifer'),
                                    ('cow', 'Cow'),
                                    ('buck', 'Buck'),
                                    ('buck_mother', 'Buck Mother'),
                                    ('buffalo', 'Buffalo'), ('doe', 'Doe'),
                                    ('ram', 'Ram'), ('ewe', 'Ewe')], string="Animal Type", required=True,
                                   help="Type of the Animal", tracking=True)
    type = fields.Selection([('ex_situ', 'Ex-Situ'), ('in_situ', 'In-Situ')], string='Source', required=True,
                            help="Type of Animal. If it is purchased from outside, then Ex-Situ else In-Situ",
                            tracking=True)
    is_ntrc_approved = fields.Boolean(string="Is NTRC Approved?",
                                      help="If the animal is NTRC Approved, then it will be considered as Productive")
    rearing_line_ids = fields.One2many('rearing.line', 'animal_id', string="Rearing Line")
    trial_line_ids = fields.One2many('trial.line', 'animal_id', string="Trial Line")
    body_weight_line_ids = fields.One2many('body.weight', 'animal_id', string="Body Weight Lines")
    isolation_line_ids = fields.One2many('isolation.line', 'animal_id', string="Isolation Lines")
    # milk_production_line_ids = fields.One2many('milk.production.line', 'animal_id', string="Milk Production Lines")
    milk_composition_test_line_ids = fields.One2many('milk.composition.test.line', 'animal_id',
                                                     string="Milk Composition Test Lines")
    animal_breeding_line_ids = fields.One2many('animal.breeding', 'animal_id', string="Breeding Ref")
    feeding_line_ids = fields.One2many('feeding.line', 'animal_id', string="Feeding Lines")
    product_id = fields.Many2one('product.product', string="Product", help="Product of the Animal")
    lot_id = fields.Many2one('stock.lot', string="Lot", help="Lot of the Animal")
    production_lot_id = fields.Many2one('stock.lot', string="Production Lot", help="Production Lot of the animal")
    straw_product_id = fields.Many2one('product.product', string='Straw of the Bull', tracking=True,
                                       help="Straw Product")
    stature = fields.Char(string='Stature', tracking=True)
    head = fields.Char(string='Head', tracking=True)
    foreend = fields.Char(string='Foreend', tracking=True)
    back = fields.Char(string='Back', tracking=True)
    rump = fields.Char(string='Rump', tracking=True)
    heel = fields.Char(string='Heel', tracking=True)
    feet = fields.Char(string='Feet', tracking=True)
    hoof = fields.Char(string='Hoof', tracking=True)
    locomotion = fields.Char(string='Locomotion', tracking=True)
    temp = fields.Char(string='Temp', tracking=True)

    bm_rump = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5')], string='Rump(Bull Mother)')
    front_ends = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5')], string='Front Ends')
    back_loin = fields.Selection([('1', '1'), ('2', '2')], string='Back/Loin')
    stature_bm = fields.Selection([('1', '1')], string='Stature(Bull Mother)')
    breed_characteristic = fields.Selection([('1', '1')], string='Breed Characteristic')
    total_frame_point = fields.Integer(string='Frame (15 Points)', compute='_compute_total_frame_point')

    ribs = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('7', '7'),
                             ('8', '8')], string='Ribs')
    chest = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6')], string='Chest')
    barrel = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4')], string='Barrel')
    thigh = fields.Selection([('1', '1'), ('2', '2')], string='Thigh')
    neck = fields.Selection([('1', '1'), ('2', '2')], string='Neck')
    skin = fields.Selection([('1', '1')], string='Skin')
    withers = fields.Selection([('1', '1'), ('2', '2')], string='Withers')
    total_dairy_strength = fields.Integer(string='Frame (25 Points)', compute='_compute_total_dairy_strength')

    movements = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5')], string='Movements')
    rear_legs_side_view = fields.Selection([('1', '1'), ('2', '2'), ('3', '3')], string='Rear Legs Side View')
    rear_legs_rear_view = fields.Selection([('1', '1'), ('2', '2'), ('3', '3')], string='Rear Legs Rear View')
    feets = fields.Selection([('1', '1'), ('2', '2'), ('3', '3')], string='Feets')
    thirl_position = fields.Selection([('1', '1'), ('2', '2')], string='Thirl Position')
    hocks = fields.Selection([('1', '1'), ('2', '2')], string='Hocks')
    bone = fields.Selection([('1', '1')], string='Bone')
    pastern = fields.Selection([('1', '1')], string='Pastern')
    total_rear_feets_legs = fields.Integer(string='Rear Feets & Legs (20 Points)',
                                           compute='_compute_total_rear_feets_legs')

    udder_depth = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('7', '7'),
                                    ('8', '8'), ('9', '9'), ('10', '10')], string='Udder (Depth)')
    udder_rear = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5'), ('6', '6'), ('7', '7'),
                                   ('8', '8'), ('9', '9'), ('10', '10')], string='Rear Udder')
    teat_placement = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5')],
                                      string='Teat Placement')
    fore_udder = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5')], string='Fore Udder')
    teats_shape_size = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5')],
                                        string='Teats Shape and Size')
    udder_balance_texture = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5')],
                                             string='Udder Balance & Texture')
    total_udder_point = fields.Integer(string='Udder (40 Points)', compute='_compute_total_udder_point')

    total_body_conformation_point = fields.Integer(string='Total Point (Out of 100)',
                                                   compute='_compute_total_body_conformation_point')

    animal_category = fields.Selection([('cattle', 'Cattle'), ('buffalo', 'Buffalo'), ('goat', 'Goat'),
                                        ('sheep', 'Sheep')], string='Animal Category', tracking=True)
    lactating_history_line_ids = fields.One2many('lactating.history.line', 'animal_id')

    animal_profile_sire_id = fields.Many2one('animal.profile', string="Sire Reference", readonly=True)
    animal_profile_dam_id = fields.Many2one('animal.profile', string="Dam Reference", readonly=True)
    et_count = fields.Integer(string="ET Count", compute="_compute_et_count")
    breeding_id = fields.Many2one('animal.breeding', string="Breeding Process",
                                  help="The breeding process that generated this animal")
    in_dry_stage = fields.Boolean(string="In Dry Stage", tracking=True)
    in_lactating_stage = fields.Boolean(string="In Lactating Stage", tracking=True)
    embryo_transfer_id = fields.Many2one('embryo.transfer', string="Embryo Transfer")
    asset_id = fields.Many2one('account.asset', string="Asset")
    book_value = fields.Float(string="Purchase Value", compute="_compute_book_value", store=False)
    asset_value = fields.Float(string="Asset Value", compute="_compute_asset_value")
    asset_count = fields.Integer(string="Asset Count", compute="_compute_asset_count")
    active = fields.Boolean(default=True)

    def _compute_asset_value(self):
        for record in self:
            asset = self.env['account.asset'].sudo().search([('animal_id', '=', record.id)], limit=1)
            if asset:
                record.asset_value = asset.original_value
            else:
                record.asset_value = 0

    def _compute_asset_count(self):
        for record in self:
            assets = self.env['account.asset'].sudo().search([('animal_id', '=', record.id)])
            record.asset_count = len(assets) if assets else 0

    @api.depends('purchase_order_id', 'purchase_order_id.order_line',
                 'purchase_order_id.order_line.animal_id')
    def _compute_book_value(self):
        for record in self:
            if record.purchase_order_id and record.purchase_order_id.order_line:
                for line in record.purchase_order_id.order_line:
                    if line.animal_id.id == record.id:
                        record.book_value = line.price_total
                        break
                    else:
                        record.book_value = 0
            else:
                record.book_value = 0

    def action_view_asset(self):
        self.ensure_one()
        asset = self.env['account.asset'].sudo().search([('animal_id', '=', self.id)], limit=1)
        return {
            'name': _('Asset'),
            'view_mode': 'list,form',
            'res_model': 'account.asset',
            'type': 'ir.actions.act_window',
            'domain': [('id', '=', asset.id)],
            'context': {'create': False, 'delete': False}
        }

    # @api.onchange('asset_id')
    # def onchange_asset_id(self):
    #     if self.asset_id:
    #         self.book_value = self.asset_id.book_value
    #     else:
    #         self.book_value = 0

    def _compute_et_count(self):
        for record in self:
            embryo_transfers = self.env['embryo.transfer'].sudo().search([('animal_id', '=', record.name)])
            if embryo_transfers:
                record.et_count = len(embryo_transfers)
            else:
                record.et_count = 0

    def action_open_et_history(self):
        self.ensure_one()
        return {
            'name': _('Embryo Transfer History'),
            'view_mode': 'tree,form',
            'res_model': 'embryo.transfer',
            'type': 'ir.actions.act_window',
            'domain': [('animal_id', '=', self.name)],
            'context': dict(self._context, create=False),
        }

    @api.onchange('transfer_regular_shed_id')
    def _onchange_transfer_regular_shed_id(self):
        for rec in self:
            if rec.transfer_regular_shed_id:
                rec.shed_id = rec.transfer_regular_shed_id.id

    @api.depends('udder_depth', 'udder_rear', 'teat_placement', 'fore_udder', 'teats_shape_size',
                 'udder_balance_texture')
    def _compute_total_udder_point(self):
        for record in self:
            record.total_udder_point = (int(record.udder_depth) + int(record.udder_rear) + int(record.teat_placement) +
                                        int(record.fore_udder) + int(record.teats_shape_size) +
                                        int(record.udder_balance_texture))

    @api.depends('movements', 'rear_legs_side_view', 'rear_legs_rear_view', 'feets', 'thirl_position', 'hocks', 'bone',
                 'pastern')
    def _compute_total_rear_feets_legs(self):
        for record in self:
            # Convert selection field values to integers and sum them up
            record.total_rear_feets_legs = (
                    int(record.movements) + int(record.rear_legs_side_view) + int(record.rear_legs_rear_view) + int(
                record.feets) + int(record.thirl_position) + int(record.thirl_position) + int(record.hocks)
                    + int(record.bone) + int(record.pastern))

    @api.depends('bm_rump', 'front_ends', 'back_loin', 'stature_bm', 'breed_characteristic')
    def _compute_total_frame_point(self):
        for record in self:
            # Convert selection field values to integers and sum them up
            record.total_frame_point = (
                    int(record.bm_rump) + int(record.front_ends) + int(record.back_loin) + int(record.stature_bm) + int(
                record.breed_characteristic))

    @api.depends('ribs', 'chest', 'barrel', 'thigh', 'neck', 'skin', 'withers')
    def _compute_total_dairy_strength(self):
        for record in self:
            # Convert selection field values to integers and sum them up
            record.total_dairy_strength = (
                    int(record.ribs) + int(record.chest) + int(record.barrel) + int(record.thigh) + int(record.neck) +
                    int(record.skin) + int(record.withers))

    @api.depends('total_dairy_strength', 'total_frame_point', 'total_rear_feets_legs', 'total_udder_point')
    def _compute_total_body_conformation_point(self):
        for record in self:
            record.total_body_conformation_point = record.total_dairy_strength + record.total_frame_point + \
                                                   record.total_rear_feets_legs + record.total_udder_point

    @api.depends('date_of_birth')
    def _compute_animal_age(self):
        for rec in self:
            if rec.date_of_birth:
                delta = relativedelta(date.today(), rec.date_of_birth)
                rec.age = delta.years + (delta.months / 12) + (delta.days / 365.25)
            else:
                rec.age = 0

    @api.depends('purchase_order_id')
    def _compute_purchase_date(self):
        for rec in self:
            if rec.purchase_order_id:
                rec.purchase_date = rec.purchase_order_id.date_order
            else:
                rec.purchase_date = False

    # @api.model
    # def create(self, vals):
    #     if vals.get('name', 'New') == 'New':
    #         type = vals.get('type')
    #         if type == 'ex_situ':
    #             purchase_order = self.env['purchase.order'].browse(vals.get('purchase_order_id'))
    #             purchase_date = purchase_order.date_order if purchase_order else None
    #             if purchase_date:
    #                 purchase_year = purchase_date.strftime('%y')
    #             else:
    #                 purchase_year = '00'
    #             sequence_number = self.env['ir.sequence'].next_by_code('animal.profile') or '000'
    #             dob_month = vals.get('date_of_birth', False) and fields.Date.from_string(
    #                 vals['date_of_birth']).strftime('%m') or False
    #             dob_year = vals.get('date_of_birth', False) and fields.Date.from_string(
    #                 vals['date_of_birth']).strftime('%y') or False
    #             vals['name'] = f"{purchase_year}{int(sequence_number)}{dob_month}{dob_year}"
    #         elif type == 'in_situ':
    #             current_year = fields.Date.today().strftime('%y')
    #             breed_name = self.breed_id.name[
    #                          :3].upper() if self.breed_id else ''  # Use first 3 letters of breed name
    #
    #             # Generate a random sequence
    #             random_sequence = self.env['ir.sequence'].next_by_code('animal.profile.calf') or '000'
    #
    #             # Construct the calf sequence name
    #             sequence = f"B{current_year}{breed_name}{random_sequence}"
    #             vals['name'] = sequence
    #         else:
    #             vals['name'] = self.env['ir.sequence'].next_by_code('animal.profile')
    #     return super(AnimalProfile, self).create(vals)

    # def button_create_calf(self):
    #     for record in self:
    #         if not record.bull_station_id:
    #             raise UserError(_('Please select Bull Station.'))
    #         if not record.breed_id:
    #             raise UserError(_('Please select Breed.'))
    #
    #         # Get the current year and breed name
    #         current_year = fields.Date.today().strftime('%y')
    #         breed_name = record.breed_id.name[
    #                      :3].upper() if record.breed_id else ''  # Use first 3 letters of breed name
    #
    #         # Generate a random sequence
    #         random_sequence = self.env['ir.sequence'].next_by_code('animal.profile.calf') or '000'
    #
    #         # Construct the calf sequence name
    #         calf_sequence = f"B{current_year}{breed_name}{random_sequence}"
    #
    #         # Create a new animal profile for the calf
    #         calf_values = {
    #             'name': calf_sequence,
    #             'date_of_birth': fields.Date.today(),
    #             'breed_id': record.breed_id.id,
    #             'bull_station_id': record.bull_station_id.id,
    #             'animal_type': 'calf',  # Set animal_type to 'calf'
    #             'dam_id': record.name,  # Assuming this animal is the dam
    #             'type': 'in_situ',  # Automatically set to in-situ
    #         }
    #         calf = self.env['animal.profile'].create(calf_values)
    #
    #         # Check if there is a product linked to the animal profile
    #         if record.product_id:
    #             # Create a new lot
    #             lot_values = {
    #                 'name': calf_sequence,  # Use the calf sequence as the lot name
    #                 'product_id': record.product_id.id,
    #             }
    #             lot = self.env['stock.lot'].create(lot_values)
    #
    #             # Create a new stock quant linked to the newly created lot
    #             quant_values = {
    #                 'product_id': record.product_id.id,
    #                 'location_id': record.bull_station_id.warehouse_id.lot_stock_id.id,  # Set appropriate location
    #                 'quantity': 1,
    #                 'lot_id': lot.id,  # Link to the newly created lot
    #             }
    #             self.env['stock.quant'].create(quant_values)
    #
    #             # Link the created lot with the new calf profile
    #             calf.lot_id = lot.id
    #
    #     return True

    def button_mark_bull(self):
        for record in self:
            # Ensure this action is only applicable to calves
            if record.animal_type not in ('calf_male', 'calf_female', 'calf'):
                raise UserError(_('This action is only applicable to calves.'))
            if not record.breed_id:
                raise UserError(_('Please select Breed.'))
            if not record.bull_station_id:
                raise UserError(_('Please select Bull Station.'))
            if record.marked_as_bull:
                raise UserError(_('This calf is already marked as bull.'))

            # Get the current year and breed name
            current_year = fields.Date.today().strftime('%y')
            breed_name = record.breed_id.name[
                         :3].upper() if record.breed_id else 'UNK'  # Use first 3 letters of breed name

            # Generate a sequence for the new bull
            sequence_number = self.env['ir.sequence'].next_by_code('animal.profile') or '000'

            # Construct the bull ID
            bull_id = f"B{current_year}{breed_name}{sequence_number}"
            if record.lot_id:
                record.lot_id.name = bull_id

            # Create a new animal profile for the bull
            bull_values = {
                'name': bull_id,
                'date_of_birth': record.date_of_birth,
                'breed_id': record.breed_id.id,
                'shed_id': record.shed_id.id,
                'species_id': record.species_id.id,
                'dam_id': record.dam_id,
                'type': record.type,
                'animal_type': 'bull',
                'product_id': record.product_id.id,  # Use the same product_id as the calf
                'lot_id': record.lot_id.id,  # Use the same lot_id as the calf
                'bull_station_id': record.bull_station_id.id,
                'calf_id': record.name,
                'marked_as_bull': True,
            }
            self.write({'marked_as_bull': True})
            self.env['animal.profile'].sudo().create(bull_values)

        return True

    def button_mark_heifer(self):
        for record in self:
            # Ensure this action is only applicable to calves
            if record.animal_type != 'calf':
                raise UserError(_('This action is only applicable to calves!'))
            if not record.breed_id:
                raise UserError(_('Please select Breed!'))
            if not record.bull_station_id:
                raise UserError(_('Please select Bull Station!'))
            if record.marked_as_heifer:
                raise UserError(_('This calf is already marked as Heifer!'))

            # Get the current year and breed name
            current_year = fields.Date.today().strftime('%y')
            breed_name = record.breed_id.name[
                         :3].upper() if record.breed_id else 'UNK'  # Use first 3 letters of breed name

            # Generate a sequence for the new bull
            sequence_number = self.env['ir.sequence'].next_by_code('animal.profile') or '000'

            # Construct the bull ID
            bull_id = f"B{current_year}{breed_name}{sequence_number}"
            if record.lot_id:
                record.lot_id.name = bull_id

            # Create a new animal profile for the bull
            bull_values = {
                'name': bull_id,
                'date_of_birth': record.date_of_birth,
                'breed_id': record.breed_id.id,
                'shed_id': record.shed_id.id,
                'species_id': record.species_id.id,
                'dam_id': record.dam_id,
                'type': record.type,
                'animal_type': 'heifer',
                'product_id': record.product_id.id,  # Use the same product_id as the calf
                'lot_id': record.lot_id.id,  # Use the same lot_id as the calf
                'bull_station_id': record.bull_station_id.id,
                'calf_id': record.name,
                'marked_as_heifer': True,
            }
            self.write({'marked_as_heifer': True})
            self.env['animal.profile'].sudo().create(bull_values)

        return True

    def _compute_display_name(self):
        for rec in self:
            animal_name = rec.animal_name if rec.animal_name else ''
            rec.display_name = f"{animal_name} {rec.name}"

    def button_change_stage(self):
        return {
            'name': "Change Stage",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'animal.stage.change',
            'view_id': self.env.ref('brac_animal_profile.animal_stage_wizard_form').id,
            'target': 'new',
            'context': {
                'default_animal_id': self.id,
            },
        }

    def write(self, vals):
        # Store original states before the update
        original_states = {record.id: record.state for record in self}

        res = super(AnimalProfile, self).write(vals)
        if 'state' in vals:
            for record in self:
                original_state = original_states.get(record.id)

                # Check if the state is changing to production and if the production_lot_id is not already set
                if vals.get('state') == 'production' and not record.production_lot_id:
                    if not record.straw_product_id:
                        raise UserError(_('Straw Product must be selected!!'))

                    # Create a new production lot
                    production_lot = self.env['stock.lot'].sudo().create({
                        'name': f"{record.name} {record.animal_name if record.animal_name else ''}",
                        'product_id': record.straw_product_id.id,
                        'animal_id': record.id
                    })
                    # Set the new production_lot_id in vals
                    record.sudo().write({'production_lot_id': production_lot.id})

                if vals.get('state') == 'lactating':
                    lactation_start_date = self.env.context.get('lactation_start_date')
                    if not lactation_start_date:
                        raise UserError(_('Please set the Lactation Start Date!'))

                    last_lactation = self.env['lactating.history.line'].sudo().search(
                        [('animal_id', '=', record.id)], order='name desc', limit=1
                    )

                    # Calculate the next lactation number
                    new_lactation_number = last_lactation.name + 1 if last_lactation else 1

                    # Create a new lactating history line for the animal
                    lactation_history_vals = {
                        'name': new_lactation_number,
                        'date_start': lactation_start_date,
                        'animal_id': record.id,
                    }
                    self.env['lactating.history.line'].sudo().create(lactation_history_vals)

                    # Log a message on the record indicating that lactation history and milk production were created
                    record.message_post(body=_(
                        "New Lactation created: lactation #%s." % new_lactation_number))

                if original_state == 'lactating' and vals.get('state') != 'lactating':
                    # Get the lactation end date from context set by the wizard
                    lactation_end_date = self.env.context.get('lactation_end_date')
                    if not lactation_end_date:
                        raise UserError(_('Please set the Lactation End Date before changing the state!'))

                    # Find the latest lactation history line for this animal
                    last_lactation = self.env['lactating.history.line'].sudo().search(
                        [('animal_id', '=', record.id)], order='name desc', limit=1
                    )

                    # Update the end date of the latest lactation history line
                    if last_lactation:
                        last_lactation.sudo().write({'date_end': lactation_end_date})
                        # Log a message on the record indicating that lactation history end date was set
                        record.message_post(
                            body=_("Lactation #%s ended on date: %s." % (last_lactation.name, lactation_end_date)))

                if original_state == 'quarantine' and vals.get('state') != 'quarantine':
                    record.quarantine_end_date = fields.Date.context_today(self)

        return res
