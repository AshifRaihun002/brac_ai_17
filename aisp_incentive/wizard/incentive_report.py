from odoo import models, fields, api
import calendar
from collections import defaultdict
from datetime import datetime, timedelta

import xlwt, base64
from io import BytesIO


class CustomMonthSelection(models.Model):
    _name = 'incentive.month.selection'
    _description = """Get selection of all months."""
    _sql_constraints = [
        ('unique_month', 'UNIQUE(name, month)',
         'A product can only have one target per month in a specific sales target.')
    ]
    name = fields.Char(string='Name')
    month = fields.Selection(lambda self: self._get_month_selection())

    @api.model
    def _get_month_selection(self):
        """Get selection of all months."""
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]


class IncentiveReportWizard(models.TransientModel):
    _name = 'aisp.incentive.wizard'
    _description = 'Incentive Report Wizard'

    fiscal_year = fields.Many2one('account.fiscal.year', string='Fiscal Year', required=True)
    month_selection = fields.Many2many('incentive.month.selection', string='Months')
    zone_ids = fields.Many2many('misl.zone', string='Zones')
    region_ids = fields.Many2many('misl.region', string='Regions')
    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Centers')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    remarks = fields.Text(string='Remarks')

    @api.onchange('zone_ids')
    def _onchange_zone_ids(self):
        self.region_ids = False
        self.asc_ids = False

    @api.onchange('region_ids')
    def _onchange_region_ids(self):
        self.asc_ids = False

    def action_fetch_data(self):
        self.ensure_one()
        data = self._prepare_report_data()
        return data
        # return self.env.ref('your_module_name.action_sales_order_report').report_action(self, data=data)

    def _prepare_report_data(self):
        self.ensure_one()
        if self.fiscal_year and not self.month_selection:
            months_in_fiscal_year = []
            month_record = self.env['incentive.month.selection'].search([])
            if month_record:
                months_in_fiscal_year.extend(month_record.ids)
            self.month_selection = [(6, 0, months_in_fiscal_year)]

        selected_months = self.month_selection
        selected_months_numbers = [int(month.month) for month in selected_months]

        # Create date range for filtering
        # start_date = self.fiscal_year.date_from
        # end_date = self.fiscal_year.date_to
        # Define the months we're interested in
        # Create date range for filtering
        start_date = self.fiscal_year.date_from
        end_date = self.fiscal_year.date_to

        # Adjust start and end dates based on selected months
        if selected_months_numbers:
            min_month = min(selected_months_numbers)
            max_month = max(selected_months_numbers)
            start_date = max(start_date, datetime(start_date.year, min_month, 1).date())

            # Calculate the last day of the max month
            if max_month == 12:
                last_day = datetime(end_date.year + 1, 1, 1) - timedelta(days=1)
            else:
                last_day = datetime(end_date.year, max_month + 1, 1) - timedelta(days=1)

            end_date = min(end_date, last_day.date())

        # Define search domain based on the selected filters
        domain = [
            ('date_order', '>=', start_date),
            ('date_order', '<=', end_date),
            ('state', 'in', ['sale', 'done'])  # Consider only confirmed and done sales
        ]
        if self.zone_ids:
            domain.append(('asc_id.zone_id', 'in', self.zone_ids.ids))
        if self.region_ids:
            domain.append(('asc_id.region_id', 'in', self.region_ids.ids))
        if self.asc_ids:
            domain.append(('asc_id', 'in', self.asc_ids.ids))

        # Fetch sale orders
        sale_orders = self.env['sale.order'].search(domain)

        months = self.month_selection.sorted(lambda m: int(m.month))
        month_names = [calendar.month_name[int(m.month)].lower() for m in months]
        # Process sale orders
        report_data = defaultdict(
            lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(int)))))
        for order in sale_orders:
            zone = order.asc_id.zone_id
            region = order.asc_id.region_id
            asc = order.asc_id
            partner = order.partner_id
            month = order.date_order.strftime('%B').lower()
            if month in month_names:
                report_data[zone][region][asc][partner][month] += sum(line.product_uom_qty for line in order.order_line)

        # Prepare the final report data
        final_report_data = []
        sl_no = 1
        for zone, zone_data in report_data.items():
            for region, region_data in zone_data.items():
                for asc, asc_data in region_data.items():
                    for partner, partner_data in asc_data.items():
                        if partner.is_aisp:
                            row = {
                                'sl_no': sl_no,
                                'zone': zone.name,
                                'region': region.name,
                                'asc': asc.name,
                                'id_of_aisp': partner.aisp_id,  # Assuming there's a code field for ASC
                                'name_of_aisp': partner.name,  # Assuming ASC has a related partner
                            }
                            total_sales = 0
                            for month in month_names:
                                sales = partner_data.get(month, 0)
                                row[month.lower()] = sales
                                total_sales += sales
                            row['total'] = total_sales
                            row['avg'] = total_sales / len(month_names) if month_names else 0

                            incentive_rule_id = self.env['ir.config_parameter'].sudo().get_param(
                                'aisp_incentive.incentive_rule_id')
                            if not incentive_rule_id:
                                raise ValueError('Incentive Rule not set')

                            incentive_rule = self.env['aisp.incentive.rule'].sudo().browse(int(incentive_rule_id))
                            if not incentive_rule.exists():
                                row['amount'] = 0
                            for slab in incentive_rule.incentive_slab_ids:
                                if slab.from_amount <= row['total'] <= slab.to_amount:
                                    row['amount'] = slab.incentive_amount * row['total']
                            # row['amount'] = total_sales * asc.semen_price  # Assuming there's a semen_price field
                            if row.get('asc') != False:
                                final_report_data.append(row)
                            sl_no += 1

        return {
            'data': final_report_data,
            'months': month_names,
            'fiscal_year': self.fiscal_year.name,
            'remarks': self.remarks,
        }

    def preview_pdf_aisp_incentive(self, report_type: str = "qweb-html"):
        report = self.env.ref("aisp_incentive.action_brac_aisp_incentive_report_wizard")
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_pdf_aisp_incentive(self):
        report = self.env.ref("aisp_incentive.action_brac_aisp_incentive_report_wizard")
        report.sudo().write({"report_type": "qweb-pdf"})
        data = self.action_fetch_data()
        return report.report_action(self, data=data)

    def print_excel_aisp_incentive(self):
        report = self.env.ref("aisp_incentive.aisp_incentive_report_xl_action")
        data = self.action_fetch_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action

    # def print_excel_aisp_incentive(self):
    #     file_name = self.name
    #     workbook = xlwt.Workbook(encoding="utf8")
    #     sheet1 = workbook.add_sheet('incentive_sheet',cell_overwrite_ok=True)
    #     format1 = xlwt.easyxf('align:horiz center;font:color black,bold true;borders:top_color black,bottom_color black,right_color black,left_color black,left thin,right thin,top thin,bottom thin;pattern:pattern solid fore_color aqua')
    #
    #     # sheet1.col(0).width = 7000
    #     sheet1.write(0,0,self.sl_no,format1)
    #
    #     data_stream = BytesIO()
    #     workbook.save(data_stream)
    #     data_out = base64.encodebytes(data_stream.getvalue())

    #     report = self.env.ref("aisp_incentive.action_brac_aisp_incentive_report_wizard")
    #     report.sudo().write({"report_type": "qweb-pdf"})
    #     data = self.action_fetch_data()
    #     return report.report_action(self, data=data)

    # @api.model
    # def _get_month_selection(self):
    #     """Get selection of all months."""
    #     return [(str(i), calendar.month_name[i]) for i in range(1, 13)]
    #
    # def action_fetch_data(self):
    #     """Fetch data dynamically for the selected months and report type."""
    #     sale_order_model = self.env['sale.order'].sudo()
    #
    #     if self.fiscal_year and not self.month_selection:
    #         months_in_fiscal_year = []
    #         month_record = self.env['custom.incentive.month.selection'].search([])
    #         if month_record:
    #             months_in_fiscal_year.extend(month_record.ids)
    #         self.month_selection = [(6, 0, months_in_fiscal_year)]
    #
    #     selected_months = self.month_selection
    #     selected_months_numbers = [int(month.month) for month in selected_months]
    #
    #     # Create date range for filtering
    #     start_date = self.fiscal_year.date_from
    #     end_date = self.fiscal_year.date_to
    #
    #     # Adjust start and end dates based on selected months
    #     if selected_months_numbers:
    #         min_month = min(selected_months_numbers)
    #         max_month = max(selected_months_numbers)
    #         start_date = max(start_date, datetime(start_date.year, min_month, 1).date())
    #
    #         # Calculate the last day of the max month
    #         if max_month == 12:
    #             last_day = datetime(end_date.year + 1, 1, 1) - timedelta(days=1)
    #         else:
    #             last_day = datetime(end_date.year, max_month + 1, 1) - timedelta(days=1)
    #
    #         end_date = min(end_date, last_day.date())
    #
    #     # Define search domain based on the selected filters
    #     domain = [
    #         ('date_order', '>=', start_date),
    #         ('date_order', '<=', end_date),
    #         ('state', 'in', ['sale', 'done'])  # Consider only confirmed and done sales
    #     ]
    #     if self.zone_ids:
    #         domain.append(('asc_id.zone_id', 'in', self.zone_ids.ids))
    #     if self.region_ids:
    #         domain.append(('asc_id.region_id', 'in', self.region_ids.ids))
    #     if self.asc_ids:
    #         domain.append(('asc_id', 'in', self.asc_ids.ids))
    #
    #     # Fetch sale orders
    #     sale_orders = sale_order_model.search(domain)
    #
    #     # Group by month, customer, and calculate sales quantity
    #     result = {}
    #     for order in sale_orders:
    #         order_month = order.date_order.month
    #         if order_month in selected_months_numbers:
    #             customer = order.partner_id.name
    #             if order_month not in result:
    #                 result[order_month] = {}
    #             if customer not in result[order_month]:
    #                 result[order_month][customer] = 0
    #             result[order_month][customer] += sum(line.product_uom_qty for line in order.order_line)
    #
    #     # Format the result
    #     formatted_result = []
    #     for month in sorted(result.keys()):
    #         for customer, quantity in result[month].items():
    #             formatted_result.append({
    #                 'month': self.env['custom.incentive.month.selection'].search([('month', '=', str(month))]).name,
    #                 'customer': customer,
    #                 'sales_quantity': quantity
    #             })
    #
    #     return formatted_result
