from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
import calendar
from datetime import date, datetime


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('capex_budget', 'CAPEX Budget')],
                                     ondelete={'capex_budget': 'set default'})


class CapexBudget(models.Model):
    _name = 'brac.capex.budget'
    _description = 'Capital Expense Budget'

    name = fields.Char(required=True)
    fiscal_id = fields.Many2one('account.fiscal.year', string="Fiscal Years")
    date_from = fields.Date(string='From Date', related='fiscal_id.date_from', store=True)
    date_to = fields.Date(string='To Date', related='fiscal_id.date_to', store=True)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    budget_line_ids = fields.One2many('brac.capex.budget.line', 'budget_id', string='CAPEX Budget Lines')
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', readonly=True, default='draft', tracking=True)
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'capex_budget')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'capex_budget')
        ], order='sequence', limit=1).id,
                                        help="Current approval stage.")
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the Production Budget is fully approved.")
    approval_history_line_ids = fields.One2many('capex.budget.approval.history', 'capex_budget_id',
                                                string="Approval History")

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'capex_budget'),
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
            'res_model': 'capex.send.back.wizard',
            'view_id': self.env.ref('brac_account_budget.send_back_wizard_form_capex').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        # self._register_send_back()
        current_stage = self.approval_stage_id

        # Find the previous stage
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'capex_budget'),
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
        self.ensure_one()
        self.env['capex.budget.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'capex_budget_id': self.id,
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
        self.ensure_one()
        return {
            'name': "Production Budget Line",
            'type': 'ir.actions.act_window',
            'view_type': 'tree',
            'view_mode': 'tree',
            'res_model': 'brac.capex.budget.line',
            'domain': [('budget_id', '=', self.id)]
        }


class CapexBudgetLine(models.Model):
    _name = 'brac.capex.budget.line'
    _description = 'CAPEX Budget Line'

    budget_id = fields.Many2one('brac.capex.budget', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string="Product", required=True)
    month = fields.Selection([(str(i), calendar.month_name[i]) for i in range(1, 13)], string="Month", required=True)
    account_id = fields.Many2one('account.account', "Account",
                                 # check_company=True,
                                 domain="[('deprecated', '=', False)]")
    quantity = fields.Float(string="Quantity")
    requisition_quantity = fields.Float(string="Requisition Quantity"
                                       )
    price_unit = fields.Float(string="Price Unit")
    budget_amount = fields.Float(string="Budget Amount", required=True, default=0.0, compute='_compute_budget_amount')
    theoretical_amount = fields.Float(string="Theoretical Amount", default=0.0)
    difference = fields.Float()
    achieve_percentage = fields.Float()

    @api.depends('account_id', 'product_id','month')
    def _calculate_theoretical_amount(self):
        account_mv_sudo = self.env['account.move.line'].sudo()
        for record in self:
            from_date = date(record.production_budget_id.date_from.year, int(record.month), 1)
            if from_date < record.production_budget_id.date_from:
                from_date = date(record.production_budget_id.date_from.year + 1, int(record.month), 1)
            to_date = date(record.production_budget_id.date_from.year, int(record.month),
                           calendar.monthrange(record.production_budget_id.date_from.year, int(record.month))[1])
            if to_date < from_date:
                to_date = date(record.production_budget_id.date_from.year + 1, int(record.month),
                               calendar.monthrange(record.production_budget_id.date_from.year + 1, int(record.month))[
                                   1])


    @api.depends('product_id', 'month')
    def _calculate_requisition_amount(self):
        requisition_sudo = self.env['brac.purchase.requisition.line']
        for record in self:
            from_date = date(record.production_budget_id.date_from.year, int(record.month), 1)
            if from_date < record.production_budget_id.date_from:
                from_date = date(record.production_budget_id.date_from.year + 1, int(record.month), 1)
            to_date = date(record.production_budget_id.date_from.year, int(record.month),
                           calendar.monthrange(record.production_budget_id.date_from.year, int(record.month))[1])
            if to_date < from_date:
                to_date = date(record.production_budget_id.date_from.year + 1, int(record.month),
                               calendar.monthrange(record.production_budget_id.date_from.year + 1, int(record.month))[
                                   1])
            # from_datetime = datetime.combine(from_date, datetime.min.time())
            # to_datetime = datetime.combine(to_date, datetime.max.time())
            record.requisition_quantity = sum(requisition_sudo.search(
                [('product_id', '=', record.product_id.id), ('requisition_id.requisition_date', '<=', to_date),
                 ('requisition_id.requisition_date', '>=', from_date), ('requisition_id.state', '=', 'done')]).mapped(
                'product_uom_qty'))

    @api.depends('product_id', 'quantity')
    def _compute_budget_amount(self):
        for line in self:
            line.budget_amount = line.quantity * line.price_unit

    @api.constrains('product_id', 'month', 'budget_id')
    def _check_unique_combination(self):
        for rec in self:
            domain = [
                ('product_id', '=', rec.product_id.id),
                ('month', '=', rec.month),
                ('budget_id.bull_station_id', '=', rec.budget_id.bull_station_id.id),
                ('id', '!=', rec.id)
            ]
            if self.search_count(domain) > 0:
                raise ValidationError(_('The combination of product and month must be unique!'))


class ApprovalHistory(models.Model):
    _name = 'capex.budget.approval.history'
    _description = 'Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'capex_budget')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'capex_budget')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    capex_budget_id = fields.Many2one('brac.capex.budget', string="Capex Budget")
    notes = fields.Text(string="Notes", readonly=True)
