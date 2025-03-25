from odoo import api, fields, models, _


# def get_years():
#     year_list = []
#     for i in range(2000, 3050):
#         year_list.append((str(i), str(i)))
#     return year_list


class FeedPlanning(models.Model):
    _name = "feed.planning"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Feed Planning"

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    from_date = fields.Date(string="From Date", help="Date of Planning Start", required=True)
    to_date = fields.Date(string="To Date", help="Date of Planning End", required=True)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station', required=True)
    feeding_planning_line_ids = fields.One2many('feed.planning.line', 'feed_planning_id', string="Feed Planning Line")
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirm')], string='Status', readonly=True,
                             tracking=True, default='draft')

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('feed.planning') or _('New')
        return super(FeedPlanning, self).create(vals)

    def button_confirm(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'confirm'


class FeedPlanningLine(models.Model):
    _name = "feed.planning.line"
    _description = "Feed Planning Line"

    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True,
                                help="The Animal you want to make the plan for",
                                domain="[('bull_station_id', '=', parent.bull_station_id), ('state', '!=', 'culling')]")
    animal_name = fields.Char(related="animal_id.animal_name", string="Name", help="Name of the Animal")
    blood_percentage_id = fields.Many2one('blood.percentage', related='animal_id.blood_percentage_id',
                                          string="Blood Percentage", help="Blood Percentage of the Animal")
    age = fields.Float(related="animal_id.age", string="Age", help="Age of the Animal")
    shed_id = fields.Many2one('animal.shed', related="animal_id.shed_id", string="Shed", help="Shed of the Animal")
    stage = fields.Selection(related="animal_id.state", string="Stage", help="Stage of the Animal")
    product_id = fields.Many2one('product.product', string="Product", required=True, help="Select the Feed")
    uom_id = fields.Many2one('uom.uom', related="product_id.uom_id", string="UoM", help="UoM of the Feed")
    last_month_body_weight = fields.Float(string="Actual Body Weight", compute="_compute_last_month_body_weight",
                                          store=True, help="Last Month Body Weight of the Animal")
    standard_body_weight = fields.Float(string="Std Weight", help="Standard Body Weight")
    std_actual_weight = fields.Float(string="STD - ACT", compute="_compute_std_actual_weight", store=True,
                                     help="Difference between the actual body weight and standard body weight. "
                                          "N.B: Here actual body weight is the last month's body weight of the Animal")
    quantity = fields.Float(string="Quantity", required=True, help="Quantity of the Feed", digits=(16, 3))
    feed_planning_id = fields.Many2one('feed.planning', string="Feed Planning")

    @api.depends('animal_id')
    def _compute_last_month_body_weight(self):
        for line in self:
            # Fetch the last recorded body weight for the animal
            body_weight_record = self.env['body.weight'].search([
                ('animal_id', '=', line.animal_id.id)
            ], limit=1, order='date desc')

            line.last_month_body_weight = body_weight_record.body_weight if body_weight_record else 0.0

    @api.depends('last_month_body_weight', 'standard_body_weight')
    def _compute_std_actual_weight(self):
        for line in self:
            if line.last_month_body_weight:
                line.std_actual_weight = line.last_month_body_weight - line.standard_body_weight
