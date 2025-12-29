from odoo import models, fields, api


class JSSEligibleProduct(models.Model):
    _inherit = 'product.template'

    is_eligible_jss = fields.Boolean(string='Is Semen', default=False)

    @api.onchange('is_eligible_jss')
    def _onchange_is_eligible_jss(self):
        for rec in self:
            if rec.is_eligible_jss:
                rec.tracking = 'lot'
            else:
                rec.tracking = 'none'

    # jss_configuration_id = fields.Many2one(
    #     'res.config.settings',
    #     string='JSS Configuration',
    #     help='Reference to the JSS configuration that applies to this product.'
    # )
    #
    # @api.model
    # def create(self, vals):
    #     if 'jss_configuration_id' in vals:
    #         vals['is_eligible_jss'] = True
    #     return super(JSSEligibleProduct, self).create(vals)
    #
    # def write(self, vals):
    #     if 'jss_configuration_id' in vals and vals['jss_configuration_id']:
    #         vals['is_eligible_jss'] = True
    #     result = super(JSSEligibleProduct, self).write(vals)
    #     return result


# class JSSValues(models.Model):
#     _inherit = 'res.company'
#     eligible_years = fields.Integer(string='Number of Years for JSS eligibility')
#     eligible_sales_quantity = fields.Integer(string='Quantity for JSS eligibility')
#     aisp_contributed_jss = fields.Integer(string='JSS amount contributed by AISP')
#     brac_contributed_jss = fields.Integer(string='JSS amount contributed by BRAC')
#

class RetirementJSSRule(models.Model):
    _name = 'brac.jss.retirement.rule'

    rule_name = fields.Char(string="Rule Name")
    retirement_jss_line_ids = fields.One2many('brac.jss.retirement.rule.line', 'retirement_jss_id', string='Rule Lines')


class RetirementJssRuleLine(models.Model):
    _name = 'brac.jss.retirement.rule.line'
    from_year = fields.Float(string='Serve Years From')
    to_year = fields.Float(string='Served Years To')
    brac_contribution_percentage = fields.Float(string='BRAC Contribution Percentage (%)')
    retirement_jss_id = fields.Many2one('brac.jss.retirement.rule', string='Rule')


class JSSConfiguration(models.TransientModel):
    _inherit = 'res.config.settings'

    eligible_years = fields.Integer(string='Number of Years for JSS eligibility',
                                    config_parameter='joint_saving_scheme.eligible_years')
    eligible_sales_quantity = fields.Integer(string='Quantity for JSS eligibility',
                                             config_parameter='joint_saving_scheme.eligible_sales_quantity')

    ln2_limit_qty = fields.Integer(string='Free LN2 Quantity Limit',
                                             config_parameter='joint_saving_scheme.ln2_limit_qty')

    jss_product_id = fields.Many2one(
        'product.product',
        domain=[('detailed_type', '=', 'service')],
        string='AISP JSS product',
        help='product associated with this AISP JSS configuration.',
        config_parameter='joint_saving_scheme.jss_product_id'
    )
    aisp_contributed_jss = fields.Integer(string='JSS amount contributed by AISP',
                                          config_parameter='joint_saving_scheme.aisp_contributed_jss')
    brac_contributed_jss = fields.Integer(string='JSS amount contributed by BRAC',
                                          config_parameter='joint_saving_scheme.brac_contributed_jss')

    jss_journal = fields.Many2one('account.journal',
                                  string='JSS Journal',
                                  domain=[('type', '=', 'general')], config_parameter='joint_saving_scheme.jss_journal',
                                  help='journal associated with JSS configuration.', )

    jss_expense_account = fields.Many2one('account.account',
                                          string='JSS Expense Account',
                                          domain=[('account_type', '=', 'expense')],
                                          config_parameter='joint_saving_scheme.jss_expense_account',
                                          help='Expense account for JSS Management', )
    jss_payable_account = fields.Many2one('account.account',
                                          string='JSS payable Account',
                                          domain=[('account_type', 'in', ('liability_current', 'liability_payable'))],
                                          config_parameter='joint_saving_scheme.jss_payable_account',
                                          help='Payable account for JSS Management', )

    jss_interest_percentage = fields.Integer(string='JSS Interest Percentage (%)',
                                             config_parameter='joint_saving_scheme.jss_interest_percentage')
    jss_retirement_rule_id = fields.Many2one('brac.jss.retirement.rule',
                                             config_parameter='joint_saving_scheme.jss_retirement_rule_id',
                                             string='Retirement Rule')
