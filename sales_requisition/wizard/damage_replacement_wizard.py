from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
from collections import defaultdict


class DamageReplacementReportWizard(models.TransientModel):
    _name = 'damage.replacement.report.wizard'
    _description = 'Damage Replacement Report Wizard'

    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    zone_ids = fields.Many2many('misl.zone', string='Zones')
    region_ids = fields.Many2many('misl.region', string='Regions')
    damage_type = fields.Selection(
        [('damage_replacement_supply_chain', 'Supply Chain'), ('damage_replacement_delivery_agent', 'Delivery Agent'),
         ('damage_replacement_asc', 'Area Sales Center'),
         ('damage_replacement_aisp', 'AISP')], string='Damage Type', default='damage_replacement_supply_chain',
        required=True)

    def _get_report_base_filename(self):
        damage_type_names = {
            'damage_replacement_supply_chain': 'Damage Replacement Supply Chain',
            'damage_replacement_delivery_agent': 'Damage Replacement Delivery Agent',
            'damage_replacement_asc': 'Damage Replacement Asc',
            'damage_replacement_aisp': 'Damage Replacement Aisp',
        }
        # Get the readable name for damage type or default to "General"
        damage_type_label = damage_type_names.get(self.damage_type, 'General')

        return f"{damage_type_label} Excel Report"

    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Centers')
    bull_station_ids = fields.Many2many('bull.station', string='Bull Stations')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    product_ids = fields.Many2many('product.product', string='Products')

    remarks = fields.Text(string='Remarks')

    @api.constrains
    def _check_to_date(self):
        for rec in self:
            if rec.to_date < rec.from_date:
                raise UserError('To Date should be greater than From Date')

    def action_fetch_data(self):
        """Fetch damage replacement data based on the given filters and group by bull_station, zone, region, and ASC."""
        self.ensure_one()
        if self.from_date > self.to_date:
            raise ValidationError('The From Date must be earlier than the To Date.')

        # Define search domain based on the selected filters
        domain = [
            ('date', '>=', self.from_date),
            ('date', '<=', self.to_date),  # Only 'asc' and 'aisp' types
            ('state', '=', 'approved'),  # Only approved replacements
        ]
        if self.product_ids:
            product_ids = self.product_ids
        else:
            product_ids = self.env['product.product'].search(
                ['|', ('is_eligible_jss', '=', True), ('is_semen_container', '=', True)])
        domain.append(('damage_replacement_lines.product_id', 'in', product_ids.ids))
        if self.zone_ids:
            domain.append(('asc_id.zone_id', 'in', self.zone_ids.ids))
        if self.region_ids:
            domain.append(('asc_id.region_id', 'in', self.region_ids.ids))
        if self.asc_ids:
            domain.append(('asc_id', 'in', self.asc_ids.ids))
        if self.bull_station_ids:
            domain.append(('bull_station_for_returning', 'in', self.bull_station_ids.ids))
        domain.append(('damage_type', '=', self.damage_type))
        # Fetch damage replacement requests based on the filtered domain
        damage_replacements = self.env['damage.replacement.request'].search(domain)

        # Prepare data for the report using nested dictionaries for grouping
        aggregated_data = defaultdict(
            lambda: defaultdict(lambda: defaultdict(
                lambda: defaultdict(lambda: defaultdict(lambda: (defaultdict(lambda: [0.0, 0.0, 0.0])))))))
        bull_station_details = {}  # Store details for each bull station
        final_report_data = []
        serial_no = 1
        for request in damage_replacements:

            if self.damage_type in ('damage_replacement_supply_chain', 'damage_replacement_delivery_agent'):
                bull_station_name = request.bull_station_id.name if request.bull_station_id else 'N/A'
            else:
                bull_station_name = request.bull_station_for_returning.name if request.bull_station_for_returning else 'N/A'
            zone_name = request.asc_id.zone_id.name if request.asc_id.zone_id else 'N/A'
            region_name = request.asc_id.region_id.name if request.asc_id.region_id else 'N/A'
            asc_name = request.asc_id.name if request.asc_id else 'N/A'
            aisp_name = request.aisp_id.name if request.aisp_id else 'N/A'
            da_name = request.delivery_agent_id.name if request.delivery_agent_id else 'N/A'
            # Store bull station details for later use
            if bull_station_name not in bull_station_details:
                bull_station_details[bull_station_name] = {
                    'zone': zone_name,
                    'region': region_name,
                    'asc_name': asc_name,
                    'aisp_name': aisp_name,
                    'da_name': da_name
                }

            # Aggregate the replaced products and quantities
            for line in request.damage_replacement_lines:
                if line.product_id.id in product_ids.ids:
                    product_name = line.product_id.name
                    dmg_qty = line.quantity
                    replaced_qty = line.replaced_quantity
                    returned_quantity = line.returned_quantity
                    if line.damage_replacement_id.damage_type == 'damage_replacement_aisp':
                        aisp_name = line.damage_replacement_id.aisp_id.name
                    elif line.damage_replacement_id.damage_type == 'damage_replacement_delivery_agent':
                        aisp_name = line.damage_replacement_id.delivery_agent_id.name
                    else:
                        aisp_name = 'N/A'
                    # Aggregate product quantities for each bull station, zone, region, and ASC
                    aggregated_data[bull_station_name][zone_name][region_name][asc_name][aisp_name][product_name][
                        0] += dmg_qty
                    aggregated_data[bull_station_name][zone_name][region_name][asc_name][aisp_name][product_name][
                        1] += returned_quantity
                    aggregated_data[bull_station_name][zone_name][region_name][asc_name][aisp_name][product_name][
                        2] += replaced_qty

            # Flatten the aggregated data into a list for the final report

        for bull_station, zone_data in aggregated_data.items():
            for zone, region_data in zone_data.items():
                for region, asc_data in region_data.items():
                    for asc, aisp_data in asc_data.items():
                        for aisp_name, products in aisp_data.items():
                            for product_name, total_qty in products.items():
                                # Create a row for each aggregated product quantity
                                row = {
                                    'serial_no': serial_no,
                                    'bull_station': bull_station,
                                    'zone': zone,
                                    'region': region,
                                    'asc_name': asc,
                                    'aisp_name': aisp_name,
                                    'da_name': aisp_name,
                                    'product_name': product_name,
                                    'product_quantity': total_qty[0],
                                    'returned_quantity': total_qty[1],
                                    'replaced_quantity': total_qty[2],
                                }
                                final_report_data.append(row)
                                serial_no += 1

        return {
            'data': final_report_data,
            'from_date': self.from_date,
            'to_date': self.to_date,
            'type': self.damage_type,
            'remarks': self.remarks,
            'damage_type': self.damage_type

        }

    def preview_pdf_report(self, report_type='qweb-html'):
        report = self.env.ref('sales_requisition.action_damage_replacement_report')
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

        # elif self.damage_type == 'damage_replacement_delivery_agent':
        #     report = self.env.ref('sales_requisition.action_damage_replacement_da_report')
        #     report.sudo().write({"report_type": report_type})
        #     return report.report_action(self)

    def print_pdf_report(self):
        report = self.env.ref('sales_requisition.action_damage_replacement_report')
        report.sudo().write({"report_type": "qweb-pdf"})
        data = self.action_fetch_data()
        # return report.report_action(self, data=data)
        return report.report_action(self)

    def download_dmg_repl_ret_report(self):
        report = self.env.ref("sales_requisition.damage_replacement_report_xl_action")
        data = self.action_fetch_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
