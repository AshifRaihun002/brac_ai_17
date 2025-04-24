from odoo import models, fields, api
from odoo.exceptions import ValidationError
import calendar
from datetime import datetime, date, timedelta


class AdvanceWizard(models.TransientModel):
    _name = 'advance.wizard'
    _description = 'Advance Wizard'

    fiscal_year = fields.Many2one('account.fiscal.year', string='Fiscal Year')
    month_selection = fields.Selection([
        ('1', 'January'),
        ('2', 'February'),
        ('3', 'March'),
        ('4', 'April'),
        ('5', 'May'),
        ('6', 'June'),
        ('7', 'July'),
        ('8', 'August'),
        ('9', 'September'),
        ('10', 'October'),
        ('11', 'November'),
        ('12', 'December')
    ], string='Month')

    zone_ids = fields.Many2many('misl.zone', string='Zone')
    region_ids = fields.Many2many('misl.region', string='Region')
    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Center(ASC)')
    remarks = fields.Char(string="Remarks")
    report_type = fields.Selection([
        ('date_range', 'Date Range'),
        ('month', 'Month')
    ], string='Report Type', default='month', required=True)

    from_date = fields.Date(string='From Date')
    to_date = fields.Date(string='To Date')

    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)

    @api.constrains
    def _check_to_date(self):
        if self.report_type == 'date_range':
            if self.from_date > self.to_date:
                raise ValidationError("From Date cannot be greater than To Date.")

    def _get_month_dates(self, fiscal_year, month):
        month_int = int(month)
        from_month_date = datetime(fiscal_year.date_from.year, month_int, 1)
        if from_month_date.date() < fiscal_year.date_from:
            from_month_date = datetime(fiscal_year.date_from.year + 1, month_int, 1)
        if month == 12:
            end_date = datetime(from_month_date.year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = datetime(from_month_date.year, month_int + 1, 1) - timedelta(days=1)
        return from_month_date.date(), end_date.date()

    def action_fetch_data(self):

        domain = []
        adjust_domain = []
        if self.zone_ids:
            # domain.append(('zone_id', 'in', self.zone_ids.ids))
            domain.append(('zone', 'in', self.zone_ids.ids))
            adjust_domain.append(('zone_id', 'in', self.zone_ids.ids))
        if self.region_ids:
            # domain.append(('region_id', 'in', self.region_ids.ids))
            domain.append(('region', 'in', self.region_ids.ids))
            adjust_domain.append(('region_id', 'in', self.region_ids.ids))
        if self.asc_ids:
            domain.append(('asc_id', 'in', self.asc_ids.ids))
            adjust_domain.append(('asc_id', 'in', self.asc_ids.ids))

        if self.report_type == 'month':
            self.from_date, self.to_date = self._get_month_dates(self.fiscal_year, self.month_selection)
        advance_sudo = self.env['brac.advance.management']

        aisp_domain = adjust_domain + [('aisp_id', '!=', False), ('advance_remaining', '>', 0)]
        aisp_advance_ids = self.env['res.partner'].sudo().search(
            aisp_domain).advance_ids.ids
        adjustment_domain = adjust_domain + [('adjustment_date', '>=', self.from_date),
                                             ('adjustment_date', '<=', self.to_date)]
        adjustment_advance_ids = self.env['advance.adjustment'].sudo().search(adjustment_domain).advance_id.ids
        domain.append(('date_of_advance', '>=', self.from_date))
        domain.append(('date_of_advance', '<=', self.to_date))
        domain.append(('state', '=', 'approved'))
        advance_ids = advance_sudo.search(domain).ids
        all_advance_ids = list(set(aisp_advance_ids + adjustment_advance_ids + advance_ids))
        advance_data = {}
        sl_no = 1
        for advance in advance_sudo.search([('id', 'in', all_advance_ids)]):
            zone_name = advance.asc_id.zone_id.name if advance.asc_id.zone_id else 'No Zone'
            region_name = advance.asc_id.region_id.name if advance.asc_id.region_id else 'No Region'
            asc_name = advance.asc_id.name
            aisp_name = advance.aisp_id.name
            brac_aisp_id = advance.aisp_id.aisp_id
            if zone_name not in advance_data:
                advance_data[zone_name] = {}

            if region_name not in advance_data[zone_name]:
                advance_data[zone_name][region_name] = {}

            if asc_name not in advance_data[zone_name][region_name]:
                advance_data[zone_name][region_name][asc_name] = {}

            if aisp_name not in advance_data[zone_name][region_name][asc_name]:
                advance_data[zone_name][region_name][asc_name][aisp_name] = {}
            opening_balance = sum(
                advance_sudo.search(
                    [('date_of_advance', '<', self.from_date), ('aisp_id', '=', advance.aisp_id.id)]).mapped(
                    'advance_received'))
            advance_data[zone_name][region_name][asc_name][aisp_name]['opening_balance'] = opening_balance
            advance_data[zone_name][region_name][asc_name][aisp_name]['brac_aisp_id'] = brac_aisp_id
            if 'deposit' not in advance_data[zone_name][region_name][asc_name][aisp_name]:
                advance_data[zone_name][region_name][asc_name][aisp_name]['deposit'] = 0
            if advance.date_of_advance >= self.from_date and advance.date_of_advance <= self.to_date:
                advance_data[zone_name][region_name][asc_name][aisp_name]['deposit'] += advance.advance_received
            if 'sale' not in advance_data[zone_name][region_name][asc_name][aisp_name]:
                advance_data[zone_name][region_name][asc_name][aisp_name]['sale'] = 0
            advance_data[zone_name][region_name][asc_name][aisp_name]['sale'] += sum(
                advance.adjustment_lines.mapped('amount'))

            advance_data[zone_name][region_name][asc_name][aisp_name]['sl_no'] = sl_no
            sl_no += 1

        return_data_list = []
        for zone, zone_data in advance_data.items():
            for region, region_data in zone_data.items():
                for asc, asc_data in region_data.items():
                    for aisp, aisp_data in asc_data.items():
                        return_data_list.append({
                            'zone': zone,
                            'region': region,
                            'asc': asc,
                            'aisp': aisp,
                            'aisp_id': aisp_data.get('brac_aisp_id', ''),
                            'opening_balance': aisp_data.get('opening_balance', 0),
                            'deposit': aisp_data.get('deposit', 0),
                            'sale': aisp_data.get('sale', 0),
                            'closing_amount': aisp_data.get('opening_balance', 0) + aisp_data.get('deposit',
                                                                                                  0) - aisp_data.get(
                                'sale', 0)
                        })

        return {
            'doc_ids': self.env.context.get('active_ids'),
            'doc_model': 'brac.sales.target',
            'data': {
                'data_lines': return_data_list,
            },
            'docs': self.env['brac.advance.management'].browse(self.env.context.get('active_ids')),
        }

    def preview_advance_report(self, report_type: str = 'qweb-html'):
        report = self.env.ref('advance_for_aisp.action_brac_advance_report')
        report.sudo().write({'report_type': report_type})
        return report.report_action(self)

    def print_advance_report(self):
        report = self.env.ref('advance_for_aisp.action_brac_advance_report')
        report.sudo().write({"report_type": "qweb-pdf"})

        data = self.action_fetch_data()
        # return report.report_action(self, data=data)
        return report.report_action(self)

    def print_excel_taget_achieve(self):
        if self.report_type == 'month':
            report = self.env.ref("advance_for_aisp.action_brac_advance_report_xlxs")
            data = self.action_fetch_data()
            action = report.report_action(self, data)
            action.update({'close_on_report_download': True})
            return action

        # elif self.report_type == 'date_range':
        #     report = self.env.ref("advance_for_aisp.action_brac_advance_daily_report_xlxs")
        #     data = self.action_fetch_data()
        #     action = report.report_action(self, data)
        #     action.update({'close_on_report_download': True})
        #     return action
