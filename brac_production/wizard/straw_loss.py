from odoo import api, models, fields
from datetime import datetime, time

class StrawLossReport(models.Model):
    _name = 'straw.loss.report.wizard'
    from_date = fields.Date(string='From Date', required=True, default=fields.Date.today)
    to_date = fields.Date(string='To Date', required=True, default=fields.Date.today)

    def action_fetch_data(self):
        date_from = datetime.combine(self.from_date, time.min)
        date_to = datetime.combine(self.to_date, time.max)
        # Search for quality checks in the given date range
        quality_checks = self.env['quality.check'].search([
            ('control_date', '>=', date_from),
            ('control_date', '<=', date_to)
        ])

        # Initialize report data
        report_data = []

        # Iterate through the quality checks and collect relevant information
        for qc in quality_checks:
            report_row = {
                'date': qc.control_date,
                'use_of_straws': qc.straw_stored_qty,
                'machine_related_loss': qc.fsp_total_loss,  # Assuming sealing_qty is related to machine issues
                'freezing_loss': qc.freezing_zone_damage_straw,
                'final_evaluation_loss': qc.qc_related_straw_loss,
                'other_loss': qc.correction,  # Assuming correction accounts for other losses
                'total_loss': qc.straw_loss_qty,
                'straw_loss_percent': (qc.straw_loss_qty / qc.filling_sealing_qty_for_motility) * 100 if qc.filling_sealing_qty_for_motility else 0,
                'actual_stored': qc.straw_stored_qty,
                'remarks': qc.remarks or ''
            }
            report_data.append(report_row)

        return report_data

    def preview_straw_loss_report(self, report_type: str = "qweb-html"):
        report = self.env.ref("brac_production.action_straw_loss")
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_straw_loss_report(self):
        report = self.env.ref("brac_production.action_straw_loss")
        report.sudo().write({"report_type": "qweb-pdf"})
        data = self.action_fetch_data()
        # return report.report_action(self, data=data)
        return report.report_action(self)

