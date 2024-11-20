from odoo import api, fields, models, _


def get_years():
    year_list = []
    for i in range(2000, 3050):
        year_list.append((str(i), str(i)))
    return year_list


class ProductionPlanning(models.Model):
    _name = 'production.planning'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Production Planning'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    month = fields.Selection([('january', 'January'), ('february', 'February'), ('march', 'March'),
                              ('april', 'April'), ('may', 'May'), ('june', 'June'), ('july', 'July'),
                              ('august', 'August'), ('september', 'September'), ('october', 'October'),
                              ('november', 'November'), ('december', 'December')], string="Month",
                             required=True, tracking=True, help="Month of the Production Planning")

    year = fields.Selection(get_years(), string="Year", required=True, tracking=True,
                            help="Year of the Production Planning")
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    production_line_ids = fields.One2many('production.planning.line', 'planning_id')

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('production.planning') or _('New')
        return super(ProductionPlanning, self).create(vals)


class ProductionPlanningLine(models.Model):
    _name = 'production.planning.line'
    _description = 'Production Planning Line'

    date = fields.Date(string='Date', required=True)
    group_id = fields.Many2one('production.grouping', string='Group', required=True)
    breed_id = fields.Many2one('animal.breed', string='Breed', required=True)
    target = fields.Float(string='Target', required=True)
    planning_id = fields.Many2one('production.planning')
