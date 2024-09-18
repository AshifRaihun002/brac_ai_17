from odoo import models, fields, api
import calendar
from collections import defaultdict
from datetime import datetime, timedelta


class IncentiveReportWizard(models.TransientModel):
    _name = 'aisp.incentive.wizard'
    _description = 'Incentive Report Wizard'

    fiscal_year = fields.Many2one('account.fiscal.year', string='Fiscal Year', required=True)
    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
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

    def _prepare_report_data(self):
        self.ensure_one()
        if not self.from_date or not self.to_date:
            raise ValueError('Please select both From Date and To Date.')

        # Ensure that 'from_date' is before 'to_date'
        if self.from_date > self.to_date:
            raise ValueError('From Date must be earlier than To Date.')

        # Extract the range of months between 'from_date' and 'to_date'
        month_list = []
        current_date = self.from_date
        while current_date <= self.to_date:
            month_list.append(current_date.strftime('%B').lower())
            current_date = current_date.replace(day=1) + timedelta(days=32)
            current_date = current_date.replace(day=1)

        # Define search domain based on the selected filters
        domain = [
            ('date_order', '>=', self.from_date),
            ('date_order', '<=', self.to_date),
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

        # Process sale orders
        report_data = defaultdict(
            lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(int)))))
        for order in sale_orders:
            zone = order.asc_id.zone_id
            region = order.asc_id.region_id
            asc = order.asc_id
            partner = order.partner_id
            month = order.date_order.strftime('%B').lower()
            if month in month_list:
                report_data[zone][region][asc][partner][month] += sum(
                    line.product_uom_qty for line in order.order_line if line.product_id.is_incentive)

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
                            for month in month_list:
                                sales = partner_data.get(month, 0)
                                row[month] = sales
                                total_sales += sales
                            row['total'] = total_sales
                            row['avg'] = total_sales / len(month_list) if month_list else 0

                            # Get incentive rules
                            incentive_rule_id = self.env['ir.config_parameter'].sudo().get_param(
                                'aisp_incentive.incentive_rule_id')
                            if not incentive_rule_id:
                                raise ValueError('Incentive Rule not set')

                            incentive_rule = self.env['aisp.incentive.rule'].sudo().browse(int(incentive_rule_id))
                            if not incentive_rule.exists():
                                row['amount'] = 0
                            else:
                                for slab in incentive_rule.incentive_slab_ids:
                                    if slab.from_amount <= row['total'] <= slab.to_amount:
                                        row['amount'] = slab.incentive_amount * row['total']
                                    else:
                                        row['amount'] = 0

                            if row.get('asc') != False:
                                final_report_data.append(row)
                            sl_no += 1

        return {
            'data': final_report_data,
            'months': month_list,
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
