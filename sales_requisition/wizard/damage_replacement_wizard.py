from odoo import models, fields, api
from odoo.exceptions import ValidationError
from collections import defaultdict

class DamageReplacementReportWizard(models.TransientModel):
    _name = 'damage.replacement.report.wizard'
    _description = 'Damage Replacement Report Wizard'

    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    zone_ids = fields.Many2many('misl.zone', string='Zones')
    region_ids = fields.Many2many('misl.region', string='Regions')
    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Centers')
    bull_station_ids = fields.Many2many('bull.station', string='Bull Stations')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    remarks = fields.Text(string='Remarks')

    def action_fetch_data(self):
        """Fetch damage replacement data based on the given filters and group by ASC."""
        self.ensure_one()
        if self.from_date > self.to_date:
            raise ValidationError('The From Date must be earlier than the To Date.')

        # Define search domain based on the selected filters
        domain = [
            ('date', '>=', self.from_date),
            ('date', '<=', self.to_date),
            ('damage_type', 'in', ['asc', 'aisp']),  # Only include 'asc' and 'aisp' types
            ('state', '=', 'approved'),  # Only consider approved replacements
        ]

        if self.zone_ids:
            domain.append(('asc_id.zone_id', 'in', self.zone_ids.ids))
        if self.region_ids:
            domain.append(('asc_id.region_id', 'in', self.region_ids.ids))
        if self.asc_ids:
            domain.append(('asc_id', 'in', self.asc_ids.ids))
        if self.bull_station_ids:
            domain.append(('bull_station_for_returning', 'in', self.bull_station_ids.ids))

        # Fetch damage replacement requests based on the filtered domain
        damage_replacements = self.env['damage.replacement.request'].search(domain)

        # Prepare data for the report using nested dictionaries for grouping and aggregation
        aggregated_data = defaultdict(lambda: defaultdict(float))  # {asc_name: {product_name: total_quantity}}
        asc_details = {}  # Store details for each ASC to use later

        for request in damage_replacements:
            asc_name = request.asc_id.name if request.asc_id else 'N/A'
            zone_name = request.asc_id.zone_id.name if request.asc_id.zone_id else 'N/A'
            region_name = request.asc_id.region_id.name if request.asc_id.region_id else 'N/A'

            # Store ASC details for later use
            if asc_name not in asc_details:
                asc_details[asc_name] = {
                    'zone': zone_name,
                    'region': region_name,
                    'asc_name': asc_name,
                }

            # Aggregate the replaced products and quantities
            for line in request.damage_replacement_lines:
                product_name = line.product_id.name
                replaced_qty = line.replaced_quantity

                # Aggregate product quantities for each ASC
                if replaced_qty > 0:
                    aggregated_data[asc_name][product_name] += replaced_qty

        # Flatten the aggregated data into a list for the final report
        final_report_data = []
        serial_no = 1

        for asc_name, products in aggregated_data.items():
            for product_name, total_qty in products.items():
                # Create a row for each aggregated product quantity
                row = {
                    'serial_no': serial_no,
                    'zone': asc_details[asc_name]['zone'],
                    'region': asc_details[asc_name]['region'],
                    'asc_name': asc_name,
                    'product_name': product_name,
                    'product_quantity': total_qty,
                }
                final_report_data.append(row)
                serial_no += 1

        return {
            'data': final_report_data,
            'from_date': self.from_date,
            'to_date': self.to_date,
            'remarks': self.remarks,
        }

    def preview_pdf_report(self, report_type='qweb-html'):
        report = self.env.ref('your_module_name.action_damage_replacement_report')
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_pdf_report(self):
        report = self.env.ref('your_module_name.action_damage_replacement_report')
        report.sudo().write({"report_type": "qweb-pdf"})
        data = self.action_fetch_data()
        return report.report_action(self, data=data)
