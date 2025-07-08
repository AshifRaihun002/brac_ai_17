from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    is_jss_calculated = fields.Boolean(string='Is JSS Calculated', default=False)


class JssInterestLine(models.Model):
    _name = 'brac.jss.interest.line'
    _description = 'JSS Interest Line'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    jss_interest_id = fields.Many2one('brac.jss.interest', string='JSS Interest', tracking=True)
    date = fields.Datetime(string='Date', default=lambda self: fields.Datetime.now())
    aisp_id = fields.Many2one('res.partner', string='AISP', tracking=True)
    brac_aisp_id = fields.Char(related='aisp_id.aisp_id', string='AISP ID', store=True)
    zone_id = fields.Many2one('misl.zone', related='aisp_id.zone_id', string='Zone', store=True, tracking=True)
    region_id = fields.Many2one('misl.region', related='aisp_id.region_id', string='Region', store=True, tracking=True)
    asc_id = fields.Many2one('misl.area.sales.center', related='aisp_id.asc_id', string='ASC', store=True,
                             tracking=True)
    from_date = fields.Date(string='From Date', related='jss_interest_id.from_date')
    to_date = fields.Date(string='To Date', related='jss_interest_id.to_date')
    opening_balance_aisp = fields.Float(string='Opening Balance AISP', tracking=True)
    opening_balance_brac = fields.Float(string='Opening Balance BRAC', tracking=True)
    closing_balance_aisp = fields.Float(string='Closing Balance AISP', tracking=True)
    closing_balance_brac = fields.Float(string='Closing Balance BRAC', tracking=True)
    total_opening_balance = fields.Float(string='Total Opening Balance', compute='_compute_total_opening_balance',
                                         tracking=True)
    total_closing_balance = fields.Float(string='Total Closing Balance', compute='_compute_total_closing_balance',
                                         tracking=True)
    cumulative_jss_contribution_brac = fields.Float(string='JSS Contribution BRAC', tracking=True)
    cumulative_jss_contribution_aisp = fields.Float(string='JSS Contribution AISP', tracking=True)

    jss_interest_aisp = fields.Float(string='JSS Interest AISP', tracking=True)
    jss_interest_brac = fields.Float(string='JSS Interest BRAC', tracking=True)
    total_jss_interest = fields.Float(string='Total JSS Interest', compute='_compute_total_jss_interest')

    is_calculated = fields.Boolean(string='Is Calculated', default=False)
    sale_order_ids = fields.Many2many('sale.order', string='Sale Orders')

    @api.depends('opening_balance_aisp', 'opening_balance_brac')
    def _compute_total_opening_balance(self):
        for record in self:
            record.total_opening_balance = record.opening_balance_aisp + record.opening_balance_brac

    @api.depends('closing_balance_aisp', 'closing_balance_brac')
    def _compute_total_closing_balance(self):
        for record in self:
            record.total_closing_balance = record.closing_balance_aisp + record.closing_balance_brac

    @api.depends('jss_interest_aisp', 'jss_interest_brac')
    def _compute_total_jss_interest(self):
        for record in self:
            record.total_jss_interest = record.jss_interest_aisp + record.jss_interest_brac

    def action_view_sale_orders(self):
        return {
            'name': 'Sale Orders',
            'view_mode': 'tree,form',
            'res_model': 'sale.order',
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', self.sale_order_ids.ids)],
        }


class JSSInterest(models.Model):
    _name = 'brac.jss.interest'
    _description = 'Calculate BRAC JSS Interest'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char()
    from_date = fields.Date(string='From Date', tracking=True)
    to_date = fields.Date(string='To Date', tracking=True)
    zone_ids = fields.Many2many('misl.zone', string='Zones', tracking=True)
    region_ids = fields.Many2many('misl.region', string='Regions', tracking=True)
    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Center(ASC)s', tracking=True)
    aisp_ids = fields.Many2many('res.partner', string='AISPs', tracking=True)
    jss_interest_lines = fields.One2many('brac.jss.interest.line', 'jss_interest_id', string='JSS Interest Lines',
                                         tracking=True)
    status = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed')], default='draft', string='Status',
                              tracking=True)

    def calculate_jss_interest(self):
        domain = [('is_aisp', '=', True), ('aisp_status', '=', 'active')]
        for rec in self:
            # if rec.status == 'confirmed':
            #     continue
            if rec.zone_ids:
                domain.append(('asc_id.zone_id', 'in', rec.zone_ids.ids))
            else:
                rec.zone_ids = self.env['misl.zone'].search([])
            if rec.region_ids:
                domain.append(('asc_id.region_id', 'in', rec.region_ids.ids))
            else:
                rec.region_ids = self.env['misl.region'].search([])
            if rec.asc_ids:
                domain.append(('asc_id', 'in', rec.asc_ids.ids))
            else:
                rec.asc_ids = self.env['misl.area.sales.center'].search([])
            if rec.aisp_ids:
                domain.append(('id', 'in', rec.aisp_ids.ids))
            else:
                rec.aisp_ids = self.env['res.partner'].search(domain)
            rec.jss_interest_lines.unlink()
            sale_order = self.env['sale.order'].sudo()
            aisp_ids = self.env['res.partner'].search(domain)
            jss_interest_percentage = self.env['ir.config_parameter'].sudo().get_param(
                'joint_saving_scheme.jss_interest_percentage')
            if not jss_interest_percentage:
                raise UserError(_("Please set BRAC contributed jss interest amount before calculation"))
            for aisp in aisp_ids:
                aisp._compute_eligible_for_jss()
                if not aisp.eligible_for_jss:
                    continue
                if not aisp.opening_aisp_calculated_jss:
                    opening_balance_aisp = aisp.opening_jss_amount * 2 / 3 - aisp.residual_balance_aisp
                else:
                    opening_balance_aisp = aisp.opening_aisp_calculated_jss

                if not aisp.opening_brac_calculated_jss:
                    opening_balance_brac = aisp.opening_jss_amount / 3 - aisp.residual_balance_brac
                else:
                    opening_balance_brac = aisp.opening_brac_calculated_jss

                if not aisp.jss_interest_aisp:
                    opening_jss_interest_aisp = aisp.jss_interest * 2 / 3
                else:
                    opening_jss_interest_aisp = aisp.jss_interest_aisp

                if not aisp.jss_interest_brac:
                    opening_jss_interest_brac = aisp.jss_interest / 3
                else:
                    opening_jss_interest_brac = aisp.jss_interest_brac

                sold_order_in_time_range = sale_order.search(
                    [('partner_id', '=', aisp.id), ('state', '=', 'sale'), ('date_order', '>=', rec.from_date),
                     ('date_order', '<=', rec.to_date), ('is_jss_calculated', '=', False)])
                if not aisp.opening_brac_calculated_jss:
                    days_from_last_jss_calculated = (fields.datetime.combine(rec.to_date, fields.datetime.max.time()) - aisp.last_interest_calculated_at).days + 154
                else:
                    days_from_last_jss_calculated = (fields.datetime.combine(rec.to_date, fields.datetime.max.time()) - aisp.last_interest_calculated_at).days
                jss_interest_aisp = opening_balance_aisp * float(
                    jss_interest_percentage) / 100 * (days_from_last_jss_calculated / 365)
                jss_interest_brac = opening_balance_brac * float(
                    jss_interest_percentage) / 100 * (days_from_last_jss_calculated / 365)
                jss_interest = jss_interest_aisp + jss_interest_brac

                cumulative_jss_contribution_brac = sum(sold_order_in_time_range.mapped('brac_contribution_jss'))
                cumulative_jss_contribution_aisp = sum(sold_order_in_time_range.mapped('aisp_contribution_jss'))
                if not aisp.opening_aisp_calculated_jss:
                    cumulative_jss_contribution_aisp = cumulative_jss_contribution_aisp + aisp.residual_balance_aisp
                    cumulative_jss_contribution_brac = cumulative_jss_contribution_brac + aisp.residual_balance_brac
                closing_balance_aisp = opening_balance_aisp + cumulative_jss_contribution_aisp + jss_interest_aisp + opening_jss_interest_aisp
                closing_balance_brac = opening_balance_brac + cumulative_jss_contribution_brac + jss_interest_brac + opening_jss_interest_brac
                # closing_balance_aisp = opening_balance_aisp + cumulative_jss_contribution_brac + cumulative_jss_contribution_aisp + jss_interest_aisp + opening_interest

                rec.jss_interest_lines.create({
                    'aisp_id': aisp.id,
                    'opening_balance_aisp': opening_balance_aisp,
                    'opening_balance_brac': opening_balance_brac,
                    'closing_balance_aisp': closing_balance_aisp,
                    'closing_balance_brac': closing_balance_brac,
                    'cumulative_jss_contribution_brac': cumulative_jss_contribution_brac,
                    'cumulative_jss_contribution_aisp': cumulative_jss_contribution_aisp,
                    'jss_interest_aisp': jss_interest_aisp,
                    'jss_interest_brac': jss_interest_brac,

                    'jss_interest_id': rec.id,
                    'sale_order_ids': [(6, 0, sold_order_in_time_range.ids)],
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
                if line.is_calculated:
                    continue
                line.aisp_id.write({
                    'opening_aisp_calculated_jss': line.closing_balance_aisp,
                    'opening_brac_calculated_jss': line.closing_balance_brac,

                    'cumulative_jss_by_brac': line.cumulative_jss_contribution_brac,
                    'cumulative_jss_by_aisp': line.cumulative_jss_contribution_aisp,

                    'jss_interest_aisp': line.jss_interest_aisp,
                    'jss_interest_brac': line.jss_interest_brac,
                    'total_jss_interest_amount': line.total_jss_interest,
                    'last_interest_calculated_at': line.date,
                })
                line.is_calculated = True
                line.sale_order_ids.write({'is_jss_calculated': True})

    def action_view_interest_lines(self):
        self.ensure_one()
        return {
            'name': 'JSS Interest Lines',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'brac.jss.interest.line',
            'domain': [('jss_interest_id', '=', self.id)],
        }

    @api.constrains('from_date', 'to_date')
    def _check_dates(self):
        for rec in self:
            if rec.from_date > rec.to_date:
                raise ValidationError("From Date must be less than or equal to To Date.")
            # same_demographic_record = self.search(
            #     ['|', '|', ('zone_ids', 'in', rec.zone_ids.ids), ('region_ids', 'in', rec.region_ids.ids),
            #      ('asc_ids', 'in', rec.asc_ids.ids)]
            # )
            # same_zone = self.search([('zone_ids', 'in', rec.zone_ids.ids)])
            # same_region = self.search([('region_ids', 'in', rec.region_ids.ids)])
            same_asc = rec.search([('asc_ids', 'in', rec.asc_ids.ids)])
            for same_record in same_asc:
                if same_record.id == rec.id:
                    continue
                if (rec.from_date >= same_record.from_date and rec.from_date <= same_record.to_date) or (
                        rec.to_date >= same_record.from_date and rec.to_date <= same_record.to_date):
                    raise ValidationError("Two records cannot have overlapping date ranges.")
            # if not rec.zone_ids.ids or not rec.region_ids.ids or not rec.asc_ids.ids:
            #     records = self.search([])
            #     for same_record in records:
            #         if (rec.from_date >= same_record.from_date and rec.from_date <= same_record.to_date) or (
            #                 rec.to_date >= same_record.from_date and rec.to_date <= same_record.to_date):
            #             raise ValidationError("Two records cannot have overlapping date ranges.")
            # for same_record in same_demographic_record:
            #     if (rec.from_date >= same_record.from_date and rec.from_date <= same_record.to_date) or (
            #             rec.to_date >= same_record.from_date and rec.to_date <= same_record.to_date):
            #         raise ValidationError("Two records cannot have overlapping date ranges.")
