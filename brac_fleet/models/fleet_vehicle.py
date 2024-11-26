from datetime import timedelta

from odoo import api, fields, models


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    tax_token_expiry_date = fields.Date(string='Tax Token Expiry Date', tracking=True)
    fitness_expiry_date = fields.Date(string='Fitness Expiry Date', tracking=True)
    smart_card_expiry_date = fields.Date(string='Smart Card Expiry Date', tracking=True)
    road_permit_expiry_date = fields.Date(string='Road Permit Expiry Date', tracking=True)
    insurance_expiry_date = fields.Date(string='Insurance Expiry Date', tracking=True)
    responsible_person_email = fields.Char(string='Responsible Person Email', tracking=True,
                                           help='Email of the Responsible Person')
    cost_maintenance_count = fields.Integer(string="Cost Maintenance", compute="_compute_cost_maintenance_count")

    def _compute_cost_maintenance_count(self):
        for rec in self:
            rec.cost_maintenance_count = self.env['cost.maintenance'].sudo().search_count(
                [('vehicle_id', '=', rec.id)])

    def button_cost_maintenance(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Cost Maintenance',
            'view_mode': 'tree,form',
            'res_model': 'cost.maintenance',
            'domain': [('vehicle_id', '=', self.id)],
            'context': dict(self._context),
        }

    def _send_fleet_expiry_date_mail(self):
        future_date = fields.Date.today() + timedelta(days=30)
        mail_template = self.env.ref('brac_fleet.fleet_expiry_email_template')
        expiry_mail_to_send = self.sudo().search(
            ['|', '|', ("tax_token_expiry_date", "=", future_date), ("fitness_expiry_date", "=", future_date),
             ("road_permit_expiry_date", "=", future_date)])
        for record in expiry_mail_to_send:
            mail_template.send_mail(record.id, force_send=True)