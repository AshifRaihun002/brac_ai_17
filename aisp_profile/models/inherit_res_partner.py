from odoo import models, fields, api, _


class AISP(models.Model):
    _inherit = 'res.partner'
    _description = 'Artificial Insemination Service Provider (AISP)'

    aisp_id = fields.Char(string='AISP ID', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    # company_type = fields.Selection([('individual', 'Individual'), ('company', 'Company')], string='Company Type',
    #                                 required=True, default='individual')
    zone_id = fields.Many2one('misl.zone', related='asc_id.zone_id', string='Zone', required=True)
    region_id = fields.Many2one('misl.region', related='asc_id.region_id', string='Region', required=True)
    thana_id = fields.Many2one('misl.thana', string='Thana', required=True)
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center', required=True)
    target_value = fields.Integer(string='Target Value')
    # eligible_for_jss = fields.Boolean(string='Eligible for Joint Saving Scheme')

    date_of_joining = fields.Datetime(string='Date of Joining')
    date_of_discontinuation = fields.Datetime(string='Date of Discontinuation')

    training_completed = fields.Boolean(string='Training Completed')
    internship_completed = fields.Boolean(string='Internship Completed')
    training_certificate = fields.Binary(string='Training Certificate')
    internship_certificate = fields.Binary(string='Internship Certificate')
    is_customer = fields.Boolean(string='Is Customer', default=False)
    is_vendor = fields.Boolean(string='Is Vendor', default=False)
    is_aisp = fields.Boolean(string='Is Aisp', default=False)

    @api.onchange('is_aisp')
    def _onchange_is_aisp(self):
        if self.is_aisp:
            self.is_customer = True

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved_by_rsm', 'Approved by RSM'),
        ('approved_by_zsm', 'Approved by ZSM'),
        ('approved_by_agm', 'Approved by AGM'),
        ('active', 'Active'),
        ('discontinued', 'Discontinued')
    ], string='Status', default='draft', tracking=True)

    total_sales = fields.Float(string='Total Sales')
    yearly_sales = fields.Float(string='Yearly Sales')
    avg_monthly_sales = fields.Float(string='Average Monthly Sales')

    @api.depends('asc_id')
    def _calculate_from_asc(self):
        if self.asc_id:
            self.region_id = self.asc_id.region_id
            self.zone_id = self.asc_id.zone_id

    @api.model
    def create(self, vals):
        if vals.get('aisp_id', _('New')) == _('New'):
            vals['aisp_id'] = self.env['ir.sequence'].next_by_code('aisp.sequence') or _('New')
        return super(AISP, self).create(vals)

    def action_submit(self):
        self.state = 'submitted'

    def action_approve_by_rsm(self):
        self.state = 'approved_by_rsm'

    def action_approve_by_zsm(self):
        self.state = 'approved_by_zsm'

    def action_approve_by_agm(self):
        self.state = 'approved_by_agm'
        self.state = 'active'
