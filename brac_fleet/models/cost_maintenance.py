from odoo import api, fields, models, _
from odoo.exceptions import UserError


class FleetCostMaintenance(models.Model):
    _name = 'cost.maintenance'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Maintaining cost per KM For each Car'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    driver_id = fields.Many2one('hr.employee', string='Driver', tracking=True, help='Driver of the Vehicle')
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', tracking=True, required=True,
                                 help='Vehicle for the Cost Maintenance')
    duty_route = fields.Char(string='Duty Route', tracking=True, help='Route of the Vehicle')
    phone = fields.Char(related='driver_id.work_phone', string='Phone', help='Phone number of the driver')
    journey_start_date = fields.Date(string='Journey Start Date', help='Date of Journey Start', tracking=True)
    posting_date = fields.Date(string='Posting Date', tracking=True)
    distribution_contact_id = fields.Many2one('hr.employee', string='Distribution Contact Name')
    distribution_contact_pin = fields.Char(related='distribution_contact_id.pin', string='Distribution Contact PIN')
    mobile = fields.Char(related='distribution_contact_id.work_phone', string='Phone')
    total_km = fields.Float(string='Total KM', tracking=True)
    total_cost = fields.Float(string='Total Cost', compute='_compute_total_cost')
    total_driver_cost = fields.Float(string='Total Driver Cost', compute='_compute_total_driver_cost')
    total_vehicle_cost = fields.Float(string='Total Vehicle Cost', compute='_compute_total_vehicle_cost')
    cost_per_km = fields.Float(string='Cost (Per KM)', compute='_compute_cost_per_km')
    mileage_per_km = fields.Float(string='Mileage (Per KM)', compute='_compute_mileage_per_km')
    cost_maintenance_line_ids = fields.One2many('cost.maintenance.line', 'cost_maintenance_id')
    kpl = fields.Float(string='KPL', compute='_compute_kpl')

    # approval_history_line_ids = fields.One2many('fleet.approval.history', 'fleet_cost_maintenance_id',
    #                                             string="Approval History")
    #
    # approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
    #                                     domain="[('config_id.approval_type', '=', 'fleet_cost_maintenance')]",
    #                                     readonly=True, help="Current approval stage.",
    #                                     default=lambda self: self.env["approval.line"].search(
    #                                         [('config_id.approval_type', '=', 'fleet_cost_maintenance')],
    #                                         order="sequence asc", limit=1))
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the cost maintenance is fully approved.")
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirm')],
                             string='Status', readonly=True, default='draft', tracking=True)

    # journal_id = fields.Many2one('account.journal', string='Journal', domain="[('type', 'in', ('bank', 'cash'))]")
    # is_posted = fields.Boolean(string='Is Posted', default=False)
    # journal_entry_count = fields.Integer(string="Journal Entry Count", compute='_compute_journal_entry_count')

    # def _compute_journal_entry_count(self):
    #     for rec in self:
    #         rec.journal_entry_count = self.env['account.move'].sudo().search_count(
    #             [('fleet_cost_maintenance_id', '=', rec.id)])

    # def action_view_journal_entries(self):
    #     self.ensure_one()
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Journal Entries',
    #         'view_mode': 'tree,form',
    #         'res_model': 'account.move',
    #         'domain': [('fleet_cost_maintenance_id', '=', self.id)],
    #         'context': dict(self._context),
    #     }

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("fleet.cost.maintenance")
        values['name'] = sequence

        res = super(FleetCostMaintenance, self).create(values)
        return res

    # def _log_approval_history(self, from_stage, to_stage, notes=''):
    #     self.env['fleet.approval.history'].create({
    #         'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
    #         'date': fields.Datetime.now(),
    #         'from_stage_id': from_stage.id,
    #         'to_stage_id': to_stage.id,
    #         'user_id': self.env.user.id,
    #         'fleet_cost_maintenance_id': self.id,
    #         'notes': notes
    #     })

    @api.depends('cost_maintenance_line_ids.cost')
    def _compute_total_cost(self):
        for rec in self:
            rec.total_cost = sum(line.cost for line in rec.cost_maintenance_line_ids)

    @api.depends('total_km', 'total_cost')
    def _compute_cost_per_km(self):
        for rec in self:
            if rec.total_km > 0:
                rec.cost_per_km = rec.total_cost / rec.total_km
            else:
                rec.cost_per_km = 0.0

    def button_confirm(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'confirm'

    # def button_post(self):
    #     self.ensure_one()
    #     if not self.journal_id:
    #         raise UserError(_("Please ensure a journal is selected!"))
    #
    #     # Grouping the lines by debit_account_id
    #     grouped_lines = {}
    #     for line in self.cost_maintenance_line_ids:
    #         if line.debit_account_id not in grouped_lines:
    #             grouped_lines[line.debit_account_id] = []
    #         grouped_lines[line.debit_account_id].append(line)
    #
    #     for debit_account_id, lines in grouped_lines.items():
    #         total_cost = sum(line.cost for line in lines)
    #
    #         # Prepare journal entry values
    #         move_vals = {
    #             'name': '/',
    #             'state': 'draft',
    #             'ref': f"Cost Maintenance for {self.name} - {debit_account_id.name}",
    #             'date': fields.Date.today(),
    #             'journal_id': self.journal_id.id,
    #             'fleet_cost_maintenance_id': self.id,
    #             'line_ids': [
    #                 (0, 0, {
    #                     'account_id': debit_account_id.id,
    #                     'name': f"Cost Maintenance {self.name}",
    #                     'debit': total_cost,
    #                     'credit': 0.0,
    #                 }),
    #                 (0, 0, {
    #                     'account_id': self.journal_id.default_account_id.id,
    #                     'name': f"Cost Maintenance {self.name}",
    #                     'debit': 0.0,
    #                     'credit': total_cost,
    #                 }),
    #             ],
    #         }
    #         move = self.env['account.move'].sudo().create(move_vals)
    #         move.sudo().action_post()
    #
    #     self.sudo().write({'is_posted': True})
    #     self.sudo().message_post(body=_(
    #         f"Journal Entries posted for {self.name} by {self.env.user.name}."))

    # def action_approve_stage(self):
    #     self.ensure_one()
    #     current_stage = self.approval_stage_id
    #     next_stage = self.env['approval.line'].search([
    #         ('config_id.approval_type', '=', 'fleet_cost_maintenance'),
    #         ('sequence', '>', current_stage.sequence)
    #     ], order='sequence', limit=1)
    #
    #     if next_stage and self.env.user in current_stage.user_ids:
    #         self._log_approval_history(current_stage, next_stage)
    #         self.approval_stage_id = next_stage.id
    #         self.state = 'approval_pending'
    #     elif next_stage and not self.env.user in current_stage.user_ids:
    #         raise UserError("You are not allowed to approve this stage.")
    #     elif not next_stage and not self.env.user in current_stage.user_ids:
    #         raise UserError("You are not allowed to approve this stage.")
    #     else:
    #         self.write({
    #             'is_approved': True,
    #             'state': 'approved'
    #         })
    #
    # def action_sent_back(self, notes=''):
    #     self.ensure_one()
    #     current_stage = self.approval_stage_id
    #
    #     # Find the previous stage
    #     previous_stage = self.env['approval.line'].search([
    #         ('config_id.approval_type', '=', 'fleet_cost_maintenance'),
    #         ('sequence', '<', current_stage.sequence)
    #     ], order='sequence DESC', limit=1)
    #
    #     if not previous_stage:
    #         raise UserError(_("This is the first stage, you cannot send it back further."))
    #
    #     # Check if the user is allowed to send back to the previous stage
    #     if previous_stage and self.env.user in current_stage.user_ids:
    #         self._log_approval_history(current_stage, previous_stage, notes=notes)
    #         self.approval_stage_id = previous_stage.id
    #         self.is_approved = False
    #         self.state = 'approval_pending'
    #     else:
    #         raise UserError(_("You are not allowed to send this record back to the previous stage."))
    #
    # def button_sent_back(self):
    #     return {
    #         'name': "Approval Send Back",
    #         'type': 'ir.actions.act_window',
    #         'view_type': 'form',
    #         'view_mode': 'form',
    #         'res_model': 'approval.sent.back.wizard.cost.maintenance',
    #         'view_id': self.env.ref('brac_fleet.sent_back_wizard_form').id,
    #         'target': 'new',
    #     }

    @api.depends('cost_maintenance_line_ids.product_id', 'cost_maintenance_line_ids.cost')
    def _compute_total_driver_cost(self):
        for rec in self:
            driver_products = rec.cost_maintenance_line_ids.filtered(lambda line: line.product_id.is_driver_cost == True)
            rec.total_driver_cost = sum(line.cost for line in driver_products)

    @api.depends('cost_maintenance_line_ids.product_id', 'cost_maintenance_line_ids.cost')
    def _compute_total_vehicle_cost(self):
        for rec in self:
            vehicle_products = rec.cost_maintenance_line_ids.filtered(lambda line: line.product_id.is_vehicle_cost == True)
            rec.total_vehicle_cost = sum(line.cost for line in vehicle_products)

    @api.depends('cost_maintenance_line_ids.cost', 'total_km')
    def _compute_mileage_per_km(self):
        for rec in self:
            fuel_cost_lines = rec.cost_maintenance_line_ids.filtered(lambda  line: line.product_id.is_fuel_cost == True)
            fuel_cost = sum(line.cost for line in fuel_cost_lines)
            if rec.total_km and rec.total_km > 0:
                rec.mileage_per_km = fuel_cost / rec.total_km
            else:
                rec.mileage_per_km = 0

    @api.depends('cost_maintenance_line_ids.quantity', 'total_km')
    def _compute_kpl(self):
        for rec in self:
            fuel_consumption_lines = rec.cost_maintenance_line_ids.filtered(lambda  line: line.product_id.is_fuel_consumption == True)
            fuel_consumption = sum(line.quantity for line in fuel_consumption_lines)
            if rec.total_km and rec.total_km > 0:
                rec.kpl = fuel_consumption / rec.total_km
            else:
                rec.kpl = 0



class CostMaintenanceLine(models.Model):
    _name = 'cost.maintenance.line'
    _description = 'Cost Maintenance Line'

    product_id = fields.Many2one('product.template', string='Type', required=True)
    quantity = fields.Float(string='Quantity')
    cost = fields.Float(string='Cost')
    debit_account_id = fields.Many2one('account.account', string="Debit Account")
    cost_maintenance_id = fields.Many2one('cost.maintenance')
    remarks = fields.Text(string='Remarks')

    # @api.onchange('product_id')
    # def _onchange_product_id(self):
    #     if self.product_id and self.product_id.property_account_expense_id:
    #         self.debit_account_id = self.product_id.property_account_expense_id
    #
    # def _get_default_debit_account(self):
    #     if self.product_id and self.product_id.property_account_expense_id:
    #         return self.product_id.property_account_expense_id.id
    #
    #     return False
