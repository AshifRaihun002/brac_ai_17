from odoo import api, fields, models, _


def get_years():
    year_list = []
    for i in range(2000, 3050):
        year_list.append((str(i), str(i)))
    return year_list


class FeedPlanning(models.Model):
    _name = "feed.planning"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Feed Planning"

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    planning_month = fields.Selection([('january', 'January'), ('february', 'February'), ('march', 'March'),
                                       ('april', 'April'), ('may', 'May'), ('june', 'June'), ('july', 'July'),
                                       ('august', 'August'), ('september', 'September'), ('october', 'October'),
                                       ('november', 'November'), ('december', 'December')], string="Month",
                                      required=True, tracking=True, help="Month of the Feed Planning")
    planning_year = fields.Selection(get_years(), string="Year", required=True, tracking=True,
                                     help="Year of the Feed Planning")
    feeding_planning_line_ids = fields.One2many('feed.planning.line', 'feed_planning_id', string="Feed Planning Line")

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('feed.planning') or _('New')
        return super(FeedPlanning, self).create(vals)


class FeedPlanningLine(models.Model):
    _name = "feed.planning.line"
    _description = "Feed Planning Line"

    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True,
                                help="The Animal you want to make the plan for")
    animal_name = fields.Char(related="animal_id.animal_name", string="Name", help="Name of the Animal")
    blood_percentage_id = fields.Many2one('blood.percentage', related='animal_id.blood_percentage_id',
                                          string="Blood Percentage", help="Blood Percentage of the Animal")
    age = fields.Float(related="animal_id.age", string="Age", help="Age of the Animal")
    shed_id = fields.Many2one('animal.shed', related="animal_id.shed_id", string="Shed", help="Shed of the Animal")
    stage = fields.Selection(related="animal_id.state", string="Stage", help="Stage of the Animal")
    product_id = fields.Many2one('product.product', string="Product", required=True, help="Select the Feed")
    last_month_body_weight = fields.Float(string="Last Month Body Weight", compute="_compute_last_month_body_weight",
                                          store=True, help="Last Month Body Weight of the Animal")
    quantity = fields.Integer(string="Quantity", required=True, help="Quantity of the Feed")
    feed_planning_id = fields.Many2one('feed.planning', string="Feed Planning")

    @api.depends('animal_id')
    def _compute_last_month_body_weight(self):
        for line in self:
            # Fetch the last recorded body weight for the animal
            body_weight_record = self.env['body.weight'].search([
                ('animal_id', '=', line.animal_id.id)
            ], limit=1, order='date desc')

            line.last_month_body_weight = body_weight_record.body_weight if body_weight_record else 0.0
