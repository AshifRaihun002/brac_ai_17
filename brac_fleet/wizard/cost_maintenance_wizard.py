from odoo import api, fields, models, _
from datetime import datetime, date, timedelta


class CostMaintenanceWizard(models.TransientModel):
    _name = 'cost.maintenance.wizard'
    _description = 'Cost Maintenance Report Wizard'

    vehicle_ids = fields.Many2many('fleet.vehicle', string='Vehicles', requried=True)

    def preview_pdf(self, report_type: str = "qweb-html"):
        report = self.env.ref("")
        report.sudo().write({"report_type": report_type})

        return report.report_action(self)

    def print_pdf(self):
        report = self.env.ref("")
        report.sudo().write({"report_type": "qweb-pdf"})

        return report.report_action(self)
