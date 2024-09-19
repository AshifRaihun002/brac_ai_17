from odoo import api, fields, models, _
from odoo.exceptions import UserError


class FleetCostMaintenance(models.Model):
    _name = 'cost.maintenance'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Maintaining cost per KM For each Car'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    driver_id = fields.Many2one('res.partner', string='Driver', tracking=True, help='Driver of the Vehicle')
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', tracking=True, required=True,
                                 help='Vehicle for the Cost Maintenance')
    duty_route = fields.Char(string='Duty Route', tracking=True, help='Route of the Vehicle')
    phone = fields.Char(related='driver_id.phone', string='Phone', help='Phone number of the driver')
    journey_start_date = fields.Date(string='Journey Start Date', help='Date of Journey Start', tracking=True)
    posting_date = fields.Date(string='Posting Date', tracking=True)
    distribution_contact_id = fields.Many2one('hr.employee', string='Distribution Contact Name & PIN')
    mobile = fields.Char(related='distribution_contact_id.work_phone', string='Phone')
    total_km = fields.Float(string='Total KM', tracking=True)
    total_cost = fields.Float(string='Total Cost', compute='_compute_total_cost')
    cost_per_km = fields.Float(string='Cost (Per KM)', compute='_compute_cost_per_km')
    cost_maintenance_line_ids = fields.One2many('cost.maintenance.line', 'cost_maintenance_id')

    approval_history_line_ids = fields.One2many('fleet.approval.history', 'fleet_cost_maintenance_id',
                                                string="Approval History")

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'fleet_cost_maintenance')]",
                                        readonly=True, help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].search(
                                            [('config_id.approval_type', '=', 'fleet_cost_maintenance')],
                                            order="sequence asc", limit=1))
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the cost maintenance is fully approved.")
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='Status', readonly=True, default='draft', tracking=True)

    journal_id = fields.Many2one('account.journal', string='Journal', domain="[('type', 'in', ('bank', 'cash'))]")
    debit_account_id = fields.Many2one('account.account', string="Debit Account")
    expense_account_id = fields.Many2one('account.account', string="Expense Account")
    is_posted = fields.Boolean(string='Is Posted', default=False)

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("fleet.cost.maintenance")
        values['name'] = sequence

        res = super(FleetCostMaintenance, self).create(values)
        return res

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['fleet.approval.history'].create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'fleet_cost_maintenance_id': self.id,
            'notes': notes
        })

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

    def button_post(self):
        self.ensure_one()
        if not self.journal_id or not self.debit_account_id or not self.expense_account_id:
            raise UserError(_("Please ensure all the accounting information are given!"))

        move_vals = {
                'name': '/',
                'state': 'draft',
                'ref': f"Cost Maintenance for {self.name}",
                'date': fields.Date.today(),
                'journal_id': self.journal_id.id,
                'fleet_cost_maintenance_id': self.id,
                'line_ids': [
                    (0, 0, {
                        'account_id': self.debit_account_id.id,
                        'name': f"Cost Maintenance {self.name}",
                        'debit': self.total_cost,
                        'credit': 0.0,
                    }),
                    (0, 0, {
                        'account_id': self.journal_id.default_account_id.id,
                        'name': f"Cost Maintenance for {self.name}",
                        'debit': 0.0,
                        'credit': self.total_cost,
                    }),
                ],
            }
        move = self.env['account.move'].sudo().create(move_vals)
        move.action_post()

        self.sudo().write({'is_posted': True})
        self.sudo().message_post(body=_(
            f"Journal Entry %s Posted by {self.env.user.name}.",
                move._get_html_link(),
        ))

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'fleet_cost_maintenance'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)

        if next_stage and self.env.user in next_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in next_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self.write({
                'is_approved': True,
                'state': 'approved'
            })

    def action_sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id

        # Find the previous stage
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'fleet_cost_maintenance'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))

        # Check if the user is allowed to send back to the previous stage
        if previous_stage and self.env.user in previous_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'approval_pending'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def button_sent_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.sent.back.wizard.cost.maintenance',
            'view_id': self.env.ref('brac_fleet.sent_back_wizard_form').id,
            'target': 'new',
        }


class CostMaintenanceLine(models.Model):
    _name = 'cost.maintenance.line'
    _description = 'Cost Maintenance Line'

    product_id = fields.Many2one('product.product', string='Type', required=True)
    quantity = fields.Float(string='Quantity')
    cost = fields.Float(string='Cost')
    cost_maintenance_id = fields.Many2one('cost.maintenance')
