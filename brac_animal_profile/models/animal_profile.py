from odoo import models, fields, api, _
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta


class AnimalProfile(models.Model):
    _name = 'animal.profile'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Animal Profile'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    state = fields.Selection([('quarantine', 'Quarantine'),
                              ('rearing', 'Rearing'),
                              ('trial', 'Trial'),
                              ('production', 'Production'),
                              ('isolation', 'Isolation'),
                              ('culling', 'Culling'),
                              ('dry', 'Dry')], string="State", tracking=True)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    animal_name = fields.Char(string="Name", help="Name of the Animal", tracking=True)
    breed_id = fields.Many2one('animal.breed', string="Breed", tracking=True, help="Breed of the Animal")
    shed_id = fields.Many2one('animal.shed', string="Shed", help="Shed of the Animal", tracking=True)
    species_id = fields.Many2one('animal.species', string="Species", help="Species of the Animal", tracking=True)
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", help="Bull Station of the Animal")
    date_of_birth = fields.Date(string="Date of Birth", tracking=True, required=True)
    age = fields.Float(string="Age (In Years)", compute="_compute_animal_age", help="Age of the Animal")
    gender = fields.Selection([('male', 'Male'), ('female', 'Female')], string="Gender", tracking=True,
                              help="Gender of the Animal")
    blood_percentage_id = fields.Many2one('blood.percentage', string="Blood Percentage",
                                          help="Blood Percentage of the Animal", tracking=True)
    mark_as_repeat_breeder = fields.Boolean(string="Mark as Repeat Breeder", help="Mark the bull as Repeat Breeder")
    purchase_order_id = fields.Many2one('purchase.order', string="Purchase Order Reference",
                                        help="Purchase Order of the Animal")
    purchase_date = fields.Date(string="Purchase Date", help="Purchase Date of the Animal",
                                compute="_compute_purchase_date")
    quarantine_start_date = fields.Date(string="Quarantine Start Date", help="Quarantine Start Date of the Animal",
                                        tracking=True)
    quarantine_end_date = fields.Date(string="Quarantine End Date", help="Quarantine End Date of the Animal",
                                      tracking=True)
    rearing_start_date = fields.Date(string="Rearing Start Date", help="Rearing Start Date of the Animal",
                                     tracking=True)
    transfer_to_regular_shed_date = fields.Date(string="Transfer to Regular Shed Date",
                                                help="Transfer to Regular Shed Date of the Animal", tracking=True)
    transfer_regular_shed_id = fields.Many2one('animal.shed', string="Shed No.", help="Regular Shed No. of the Animal",
                                               tracking=True)
    quarantine_height = fields.Float(string="Quarantine Height", help="Quarantine Height of the Animal")
    quarantine_bcs_score = fields.Selection([('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'), ('5', '5')],
                                            string="BCS Score at quarantine", help="BCS Score at quarantine")
    animal_type = fields.Selection([('bull', 'Bull'),
                                    ('bull_mother', 'Bull Mother'),
                                    ('calf', 'Calf'),
                                    ('heifer', 'Heifer'),
                                    ('cow', 'Cow'),
                                    ('buck', 'Buck'),
                                    ('buck_mother', 'Buck Mother'),
                                    ('buffalo', 'Buffalo')], string="Animal Type", required=True,
                                   help="Type of the Animal", tracking=True)
    type = fields.Selection([('ex_situ', 'Ex-Situ'), ('in_situ', 'In-Situ')], string='Type', required=True,
                            help="Type of Animal. If it is purchased from outside, then Ex-Situ else In-Situ",
                            tracking=True)
    is_ntrc_approved = fields.Boolean(string="Is NTRC Approved?",
                                      help="If the animal is NTRC Approved, then it will be considered as Productive")
    rearing_line_ids = fields.One2many('rearing.line', 'animal_id', string="Rearing Line")
    trial_line_ids = fields.One2many('trial.line', 'animal_id', string="Trial Line")
    body_weight_line_ids = fields.One2many('body.weight', 'animal_id', string="Body Weight Lines")
    isolation_line_ids = fields.One2many('isolation.line', 'animal_id', string="Isolation Lines")
    milk_production_line_ids = fields.One2many('milk.production.line', 'animal_id', string="Milk Production Lines")
    milk_composition_test_line_ids = fields.One2many('milk.composition.test.line', 'animal_id',
                                                     string="Milk Composition Test Lines")
    breeding_line_ids = fields.One2many('breeding.line', 'animal_id', string="Breeding Lines")
    product_id = fields.Many2one('product.product', string="Product", help="Product of the Animal")
    lot_id = fields.Many2one('stock.quant', string="Lot", help="Lot of the Animal")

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

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            type = vals.get('type')
            if type == 'ex_situ':
                purchase_order = self.env['purchase.order'].browse(vals['purchase_order_id'])
                purchase_date = purchase_order.date_order if purchase_order else None
                if purchase_date:
                    purchase_year = purchase_date.strftime('%y')
                else:
                    purchase_year = '00'
                sequence_number = self.env['ir.sequence'].next_by_code('animal.profile') or '000'
                dob_month = vals.get('date_of_birth', False) and fields.Date.from_string(
                    vals['date_of_birth']).strftime('%m') or False
                dob_year = vals.get('date_of_birth', False) and fields.Date.from_string(
                    vals['date_of_birth']).strftime('%y') or False
                vals['name'] = f"{purchase_year}-{int(sequence_number)}-{dob_month}-{dob_year}"
            else:
                vals['name'] = self.env['ir.sequence'].next_by_code('animal.profile')
        return super(AnimalProfile, self).create(vals)
