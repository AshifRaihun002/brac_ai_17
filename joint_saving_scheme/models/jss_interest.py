from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    is_jss_calculated = fields.Boolean(string='Is JSS Calculated', default=False)


class JssInterestLine(models.Model):
    _name = 'brac.jss.interest.line'
    _description = 'JSS Interest Line'

    jss_interest_id = fields.Many2one('brac.jss.interest', string='JSS Interest')
    date = fields.Datetime(string='Date', default=lambda self: fields.Datetime.now())
    aisp_id = fields.Many2one('res.partner', string='AISP')
    brac_aisp_id = fields.Many2one(related='aisp_id.aisp_id', string='AISP ID')
    opening_balance = fields.Float(string='Opening Balance')
    closing_balance = fields.Float(string='Closing Balance')
    cumulative_jss_contribution_brac = fields.Float(string='Cumulative JSS Contribution BRAC')
    cumulative_jss_contribution_aisp = fields.Float(string='Cumulative JSS Contribution AISP')
    jss_interest = fields.Float(string='JSS Interest')


class JSSInterest(models.Model):
    _name = 'brac.jss.interest'
    _description = 'Calculate BRAC JSS Interest'

    name = fields.Char()
    from_date = fields.Date(string='From Date')
    to_date = fields.Date(string='To Date')
    zone_ids = fields.Many2many('misl.zone', string='Zones')
    region_ids = fields.Many2many('misl.region', string='Regions')
    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Center(ASC)s')
    jss_interest_lines = fields.One2many('brac.jss.interest.line', 'jss_interest_id', string='JSS Interest Lines')
    status = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed')], default='draft', string='Status')

    def calculate_jss_interest(self):
        domain = [('is_aisp', '=', True), ('aisp_status', '=', 'active')]
        for rec in self:
            # if rec.status == 'confirmed':
            #     continue
            if rec.zone_ids:
                domain.append(('asc_id.zone_id', 'in', rec.zone_ids.ids))
            if rec.region_ids:
                domain.append(('asc_id.region_id', 'in', rec.region_ids.ids))
            if rec.asc_ids:
                domain.append(('asc_id', 'in', rec.asc_ids.ids))
            rec.jss_interest_lines.unlink()
            sale_order = self.env['sale.order'].sudo()
            aisp_ids = self.env['res.partner'].search(domain)
            jss_interest_percentage = self.env['ir.config_parameter'].sudo().get_param(
                'joint_saving_scheme.jss_interest_percentage')
            if not jss_interest_percentage:
                raise UserError(_("Please set BRAC contributed jss interest amount before calculation"))
            for aisp in aisp_ids:
                if not aisp.opening_calculated_jss_amount:
                    opening_balance = aisp.opening_jss_amount
                else:
                    opening_balance = aisp.opening_calculated_jss_amount
                opening_interest = aisp.jss_interest
                sold_order_in_time_range = sale_order.search(
                    [('partner_id', '=', aisp.id), ('state', '=', 'sale'), ('date_order', '>=', rec.from_date),
                     ('date_order', '<=', rec.to_date)])
                jss_interest = opening_balance * float(jss_interest_percentage) / 100
                cumulative_jss_contribution_brac = sum(sold_order_in_time_range.mapped('brac_contribution_jss'))
                cumulative_jss_contribution_aisp = sum(sold_order_in_time_range.mapped('aisp_contribution_jss'))
                closing_balance = opening_balance + cumulative_jss_contribution_brac + cumulative_jss_contribution_aisp + jss_interest + opening_interest


                rec.jss_interest_lines.create({
                    'aisp_id': aisp.id,
                    'opening_balance': opening_balance,
                    'closing_balance': closing_balance,
                    'cumulative_jss_contribution_brac': cumulative_jss_contribution_brac,
                    'cumulative_jss_contribution_aisp': cumulative_jss_contribution_aisp,
                    'jss_interest': jss_interest,
                    'jss_interest_id': rec.id,
                })

                # aisp.write({
                #     'opening_jss_amount': opening_balance,
                #     'grand_total_jss': closing_balance,
                #     'cumulative_jss_by_brac': cumulative_jss_contribution_brac,
                #     'cumulative_jss_by_aisp': cumulative_jss_contribution_aisp,
                #     'total_jss_interest_amount': jss_interest,
                # })
    def action_confirm(self):
        for rec in self:
            rec.status = 'confirmed'
            for line in rec.jss_interest_lines:
                line.aisp_id.write({
                    'opening_calculated_jss_amount': line.closing_balance,
                    'cumulative_jss_by_brac': line.cumulative_jss_contribution_brac,
                    'cumulative_jss_by_aisp': line.cumulative_jss_contribution_aisp,
                    'jss_interest_calculated': line.jss_interest,
                    'last_interest_calculated_at': line.date,
                })
            slae_order = self.env['sale.order'].sudo()
            sale_order_ids = slae_order.search([('partner_id', 'in', rec.jss_interest_lines.mapped('aisp_id').ids),
                                                ('state', '=', 'sale')])
            sale_order_ids.write({'is_jss_calculated': True})

    def action_view_interest_lines(self):
        self.ensure_one()
        return {
            'name': 'JSS Interest Lines',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree',
            'res_model': 'brac.jss.interest.line',
            'domain': [('jss_interest_id', '=', self.id)],
        }

    @api.constrains('from_date', 'to_date')
    def _check_dates(self):
        for rec in self:
            if rec.from_date > rec.to_date:
                raise ValidationError("From Date must be less than or equal to To Date.")
            same_range_record = self.search([('from_date', '<=', rec.to_date), ('to_date', '>=', rec.from_date)])
            if len(same_range_record) > 1:
                raise ValidationError("Two records cannot have overlapping date ranges.")
