from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import calendar
from datetime import datetime, date, time


class ProductionBudget(models.Model):
    _name = 'brac.production.budget'
    _description = 'Production Budget'

    name = fields.Char(string="Name", required=True)
    fiscal_year = fields.Many2one('account.fiscal.year', string='Fiscal Year', required=True)
    date_from = fields.Date(string="From Date", related='fiscal_year.date_from')
    date_to = fields.Date(string="To Date", related='fiscal_year.date_to')
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    production_budget_line_ids = fields.One2many('brac.production.budget.line', 'production_budget_id',
                                                 string="Production Budget Line")

    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', readonly=True, default='draft', tracking=True)
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'sal')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'production_budget')
        ], order='sequence', limit=1).id,
                                        help="Current approval stage.")
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the Production Budget is fully approved.")
    approval_history_line_ids = fields.One2many('production.budget.approval.history', 'production_budget_id',
                                                string="Approval History")

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'production_budget'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)
        if next_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        elif not next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self._log_approval_history(current_stage, next_stage)
            self.write({
                'is_approved': True,
                'state': 'approved'
            })
        # if next_stage.is_final():
        #     self.approval_stage_id = next_stage.id
        #     self.is_approved = True
        #     self.state = 'approved'
        # elif next_stage and self.env.user in next_stage.user_ids:
        #     self._log_approval_history(current_stage, next_stage)
        #     self.approval_stage_id = next_stage.id
        #     self.state = 'approval_pending'
        # elif next_stage and not self.env.user in next_stage.user_ids:
        #     raise UserError("You are not allowed to approve this stage.")

    def action_send_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.send.back.wizard',
            'view_id': self.env.ref('production_budget.send_back_wizard_form').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        # self._register_send_back()
        current_stage = self.approval_stage_id

        # Find the previous stage
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'production_budget'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))

        # Check if the user is allowed to send back to the previous stage
        if previous_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'approval_pending'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['production.budget.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'production_budget_id': self.id,
            'notes': notes
        })

    @api.constrains('date_from', 'date_to')
    def _check_date(self):
        if self.date_from and self.date_to:
            if self.date_from >= self.date_to:
                raise ValidationError(_('Date from should be less than date to.'))

    def calculate_practical_amount(self):
        for record in self:
            for line in record.production_budget_line_ids:
                line.calculate_practical_amount()

    def action_view_production_budget_lines(self):
        return {
            'name': "Production Budget Line",
            'type': 'ir.actions.act_window',
            'view_type': 'tree',
            'view_mode': 'tree',
            'res_model': 'brac.production.budget.line',
            'domain': [('production_budget_id', '=', self.id)]
        }


class ProductionBudgetLine(models.Model):
    _name = 'brac.production.budget.line'
    _description = 'Production Budget Line'

    # _sql_constraints = [
    #     ('unique_combination', 'unique( product_id, month)',
    #      'The combination of product and month must be unique!')
    # ]
    name = fields.Char(string="Name")
    production_budget_id = fields.Many2one('brac.production.budget', string="Production Budget", required=True)
    product_id = fields.Many2one('product.product', string="Product", required=True)
    month = fields.Selection([(str(i), calendar.month_name[i]) for i in range(1, 13)], string="Month", required=True)
    planned_amount = fields.Float(string="Budget Amount", required=True, default=0.0)
    practical_amount = fields.Float(string="Practical Amount", default=0.0, readonly=True)
    theoretical_amount = fields.Float(string="Theoretical Amount", compute='_compute_theoretical_amount', default=0.0)
    difference = fields.Float(string="Difference", compute='_compute_difference', default=0.0)
    achieve_percentage = fields.Float(string="Achieve Percentage", compute='_compute_achieve_percentage', default=0.0)

    @api.constrains('product_id', 'month', 'production_budget_id')
    def _check_unique_combination(self):
        for rec in self:
            domain = [
                ('product_id', '=', rec.product_id.id),
                ('month', '=', rec.month),
                ('production_budget_id.bull_station_id', '=', rec.production_budget_id.bull_station_id.id),
                ('id', '!=', rec.id)
            ]
            if self.search_count(domain) > 0:
                raise ValidationError(_('The combination of product and month must be unique!'))

    @api.depends('planned_amount', 'practical_amount', 'month')
    def calculate_practical_amount(self):
        production_sudo = self.env['mrp.production'].sudo()
        for record in self:

            from_date = date(record.production_budget_id.date_from.year, int(record.month), 1)
            if from_date < record.production_budget_id.date_from:
                from_date = date(record.production_budget_id.date_from.year + 1, int(record.month), 1)
            to_date = date(record.production_budget_id.date_from.year, int(record.month),
                           calendar.monthrange(record.production_budget_id.date_from.year, int(record.month))[1])
            if to_date < from_date:
                to_date = date(record.production_budget_id.date_from.year + 1, int(record.month),
                               calendar.monthrange(record.production_budget_id.date_from.year+1, int(record.month))[1])
            from_datetime = datetime.combine(from_date, datetime.min.time())
            to_datetime = datetime.combine(to_date, datetime.max.time())
            production_ids = production_sudo.search([('date_finished', '>=', from_datetime),
                                                     ('date_finished', '<=', to_datetime),
                                                     ('product_id', '=', record.product_id.id),
                                                     ('bull_station_id.warehouse_id', '=',
                                                      record.production_budget_id.bull_station_id.warehouse_id.id),
                                                     ('state', '=', 'done')])

            record.practical_amount = sum(production_ids.mapped('product_qty'))

    @api.depends('planned_amount', 'practical_amount', 'month')
    def _compute_theoretical_amount(self):
        for record in self:
            record.theoretical_amount = record.planned_amount
            if int(record.month) == datetime.now().month and datetime.now().date() < record.production_budget_id.date_to:
                month_days = calendar.monthrange(datetime.now().year, int(record.month))[
                    1]
                day_elapsed = (datetime.now() - datetime(datetime.now().year,
                                                         int(record.month), 1)).days + 1
                record.theoretical_amount = (record.planned_amount / month_days) * day_elapsed

    @api.depends('planned_amount', 'practical_amount')
    def _compute_difference(self):
        for record in self:
            record.difference = 0
            record.difference = record.planned_amount - record.practical_amount

    @api.depends('planned_amount', 'practical_amount')
    def _compute_achieve_percentage(self):
        for record in self:
            record.achieve_percentage = 0
            if record.planned_amount != 0:
                record.achieve_percentage = (record.practical_amount / record.planned_amount) * 100
