from odoo import api, fields, models, _
from odoo.exceptions import UserError


class CostMaintenanceWizard(models.TransientModel):
    _name = 'cost.maintenance.wizard'
    _description = 'Cost Maintenance Report Wizard'

    vehicle_ids = fields.Many2many('fleet.vehicle', string='Vehicles', requried=True)
    from_date = fields.Date(string="From Date")
    to_date = fields.Date(string="To Date")

    @api.constrains('from_date', 'to_date')
    def _check_date_range(self):
        for rec in self:
            if rec.from_date > rec.to_date:
                raise UserError(_("The From Date cannot be greater than the To Date!"))

    def get_detailed_report_data(self, vehicle):
        vehicle_transaction_list = []
        cost_maintenance = self.env['cost.maintenance']

        cost_maintenance_data = cost_maintenance.sudo().search([('vehicle_id', '=', vehicle.id),
                                                                ('journey_start_date', '>=', self.from_date),
                                                                ('journey_start_date', '<=', self.to_date)])
        for data in cost_maintenance_data:
            cost_maintenance_dict = {
                'vehicle_id': data.vehicle_id.id,
                'vehicle_name': data.vehicle_id.display_name,
                'driver_name': data.driver_id.display_name,
                'fuel_consumption': data.cost_maintenance_line_ids.filtered(
                    lambda line: line.product_id.is_fuel_consumption == True).quantity,
                'fuel_cost': data.cost_maintenance_line_ids.filtered(
                    lambda line: line.product_id.is_fuel_cost == True).cost,
                'mobil_change': data.cost_maintenance_line_ids.filtered(
                    lambda line: line.product_id.is_mobil_cost == True).cost,
                'filter': data.cost_maintenance_line_ids.filtered(
                    lambda line: line.product_id.is_filter_cost == True).cost,
                'toll': data.cost_maintenance_line_ids.filtered(
                    lambda line: line.product_id.is_toll_cost == True).cost,
                'other_cost': data.cost_maintenance_line_ids.filtered(
                    lambda line: line.product_id.is_other_vehicle_cost == True).cost,
                'total_vehicle_cost': data.total_vehicle_cost,
                'total_km': data.total_km,
                'mileage_per_km': data.mileage_per_km,
                'ta_da': data.cost_maintenance_line_ids.filtered(
                    lambda line: line.product_id.is_driver_ta_da == True).cost,
                'overtime': data.cost_maintenance_line_ids.filtered(
                    lambda line: line.product_id.is_driver_overtime_cost == True).cost,
                'salary': data.cost_maintenance_line_ids.filtered(
                    lambda line: line.product_id.is_driver_salary == True).cost,
                'total_driver_cost': data.total_driver_cost,
                'total_cost': data.total_cost
            }

            vehicle_transaction_list.append(cost_maintenance_dict)

        return vehicle_transaction_list

    def generate_report(self):
        report_data = []
        for vehicle in self.vehicle_ids:
            vehicle_data = {
                'vehicle_name': vehicle.display_name,
                'transaction_list': self.get_detailed_report_data(vehicle)
            }
            report_data.append(vehicle_data)

        return report_data

    def preview_pdf(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_fleet.action_cost_maintenance_report")
        report.sudo().write({"report_type": report_type})

        return report.report_action(self)

    def print_pdf(self):
        report = self.env.ref("brac_fleet.action_cost_maintenance_report")
        report.sudo().write({"report_type": "qweb-pdf"})

        return report.report_action(self)
