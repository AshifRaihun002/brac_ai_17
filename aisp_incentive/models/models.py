from odoo import models, fields, api, _
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta
import logging

_logger = logging.getLogger(__name__)


class IncentivePremium(models.Model):
    _inherit = 'product.template'

    is_incentive = fields.Boolean(string='Is Incentive Eligible Product',
                                  help="Indicates if the product is an Insurance Eligible product.")


class IncentiveRule(models.Model):
    _name = 'aisp.incentive.rule'
    _description = 'Incentive Rule'

    name = fields.Char(string='Name', required=True)
    incentive_slab_ids = fields.One2many('aisp.incentive.slab', 'incentive_rule_id', string='Incentive Slabs')

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            # vals['installment_no'] = self.env['ir.sequence'].next_by_code('aisp.loan.installment.id') or 'New'
            vals['name'] = self.env['ir.sequence'].next_by_code('aisp.incentive.rule') or 'New'
        return super(IncentiveRule, self).create(vals)


class IncentiveSlab(models.Model):
    _name = 'aisp.incentive.slab'
    _description = 'Incentive Slab'

    incentive_rule_id = fields.Many2one('aisp.incentive.rule', string='Incentive Rule')
    name = fields.Char(string='Name')
    from_amount = fields.Float(string='From Quantity')
    to_amount = fields.Float(string='To Quantity')
    incentive_amount = fields.Float(string='Incentive Amount per Unit')


class IncentiveConfiguration(models.TransientModel):
    _inherit = 'res.config.settings'

    minimum_sales_quantity = fields.Integer(string=' Minimum Sales Quantity for Incentive eligibility',
                                            config_parameter='aisp_incentive.minimum_sales_quantity')

    # incentive_product_id = fields.Many2one(
    #     'product.product',
    #     domain=[('detailed_type', '=', 'service')],
    #     string='AISP Incentive product',
    #     help='product associated with this AISP Incentive configuration.',
    #     config_parameter='aisp_incentive.incentive_product_id'
    # )
    incentive_rule_id = fields.Many2one('aisp.incentive.rule', string='Incentive Rule',
                                        config_parameter='aisp_incentive.incentive_rule_id')
    incentive_journal = fields.Many2one('account.journal',
                                        string='Incentive Journal',
                                        domain=[('type', 'in', ('bank', 'cash'))],
                                        config_parameter='aisp_incentive.incentive_journal',
                                        help='journal associated with Incentive configuration.', )

    incentive_expense_account = fields.Many2one('account.account',
                                                string='Incentive Expense Account',
                                                domain=[('account_type', '=', 'expense')],
                                                config_parameter='aisp_incentive.incentive_expense_account',
                                                help='Expense account for Incentive Management', )


class AISPIncentiveLine(models.Model):
    _name = 'aisp.incentive.line'
    _description = 'Artificial Insemination Service Provider (AISP) Incentive Line'
    name = fields.Char(string='Name')
    incentive_id = fields.Many2one('aisp.incentive', string='Incentive')
    from_date = fields.Date(string='From Date', related='incentive_id.from_date', readonly=True)
    to_date = fields.Date(string='To Date', related='incentive_id.to_date', readonly=True)
    aisp_id = fields.Many2one('res.partner', string='AISP', required=True)
    aisp_brac_id = fields.Char(string="AISP ID", related='aisp_id.aisp_id')
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)', related='aisp_id.asc_id',
                             readonly=True)
    asc_code = fields.Char('ASC Code', related='asc_id.code')
    aisp_code = fields.Char(string='AISP Code', related='aisp_id.aisp_id', readonly=True)
    sales_quantity = fields.Integer(string='Sales Quantity', compute='_compute_sales_quantity', store=True)
    incentive_amount = fields.Float(string='Incentive Amount', compute='_compute_incentive_amount', store=True)
    average_sales_qty = fields.Float(string='Average Sales Quantity', compute='_compute_average_sales_qty', store=True)
    config_slab_name = fields.Char(string='Name')

    def get_number_of_months(self):
        self.ensure_one()
        delta = relativedelta(self.to_date, self.from_date)
        months = delta.years * 12 + delta.months
        if self.to_date and self.from_date:
            if self.to_date.day >= self.from_date.day:
                months += 1
        return months

    @api.constrains
    def _check_to_date(self):
        for rec in self:
            if rec.to_date < rec.from_date:
                raise UserError('To Date should be greater than From Date')

    @api.depends('from_date', 'to_date', 'aisp_id')
    def _compute_sales_quantity(self):
        for rec in self:
            rec.sales_quantity = 0
            sales = self.env['sale.order'].sudo().search([
                ('partner_id', '=', rec.aisp_id.id),
                ('date_order', '>=', rec.from_date),
                ('date_order', '<=', rec.to_date)
            ])
            for sales_line in sales.mapped('order_line'):
                if sales_line.product_id.is_incentive:
                    rec.sales_quantity += sales_line.product_uom_qty
            # if rec.sales_quantity == 0:
            #     rec.unlink()

    @api.depends('sales_quantity')
    def _compute_average_sales_qty(self):
        for rec in self:
            no_of_months = rec.get_number_of_months()
            rec.average_sales_qty = rec.sales_quantity / max(no_of_months, 1)

    @api.depends('average_sales_qty')
    def _compute_incentive_amount(self):
        for rec in self:
            if rec.sales_quantity == 0:
                continue
            incentive_rule_id = self.env['ir.config_parameter'].sudo().get_param('aisp_incentive.incentive_rule_id')
            if not incentive_rule_id:
                raise ValueError('Incentive Rule not set')

            incentive_rule = self.env['aisp.incentive.rule'].sudo().browse(int(incentive_rule_id))
            if not incentive_rule.exists():
                rec.incentive_amount = 0
                continue

            rec.incentive_amount = 0
            exiting_to_amount = 0
            for slab in incentive_rule.incentive_slab_ids:
                exiting_to_amount = slab.to_amount
                if slab.from_amount <= rec.average_sales_qty <= slab.to_amount:
                    rec.incentive_amount = slab.incentive_amount * rec.sales_quantity
                    rec.config_slab_name = slab.name
                    break
            if exiting_to_amount < rec.average_sales_qty:
                rec.incentive_amount = incentive_rule.incentive_slab_ids.sorted(key=lambda x: x.to_amount)[
                                           -1].incentive_amount * rec.sales_quantity
                rec.config_slab_name = incentive_rule.incentive_slab_ids.sorted(key=lambda x: x.to_amount)[
                    -1].name
            if rec.incentive_amount == 0:
                rec.unlink()


class AISPIncentive(models.Model):
    _name = 'aisp.incentive'
    _description = 'Artificial Insemination Service Provider (AISP) Incentive'

    name = fields.Char(string='Name', required=True, readonly=True, default='New')
    ref = fields.Char(string='Reference')
    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)', required=True)
    asc_code = fields.Char('ASC Code', related='asc_id.code')
    incentive_lines = fields.One2many('aisp.incentive.line', 'incentive_id',
                                      string='Incentive Lines', readonly=False)
    total_incentive_amount = fields.Integer(string='Total Incentive Amount', compute='_compute_total_incentive_amount',
                                            readonly=True)
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved'),
                              ('canceled', 'Canceled')],
                             string='State', readonly=True, default='draft', tracking=True)
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'aisp_incentive')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_incentive')
        ], order='sequence', limit=1).id,
                                        help="Current approval stage.")

    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the approval process is fully approved.")
    approval_history_line_ids = fields.One2many('aisp.incentive.approval.history', 'incentive_id',
                                                string="Approval History")

    journal_id = fields.Many2one('account.journal', string="Journal", help="Journal for Incentive",
                                 domain=[('type', 'in', ('bank', 'cash'))],
                                 default=lambda self: int(self.env['ir.config_parameter'].sudo().get_param(
                                     'aisp_incentive.incentive_journal')), required=True)

    debit_account_id = fields.Many2one('account.account', string="Debit Account", help="Debit Journal for Incentive",
                                       domain=[('account_type', '=', 'expense')],
                                       default=lambda self: int(self.env['ir.config_parameter'].sudo().get_param(
                                           'aisp_incentive.incentive_expense_account')), required=True)
    is_paid = fields.Boolean(string="Is Paid", default=False)
    move_id = fields.Many2one('account.move', string="Journal Entry", readonly=True)

    @api.constrains
    def _check_to_date(self):
        for rec in self:
            if rec.to_date < rec.from_date:
                raise UserError('To Date should be greater than From Date')

    def _is_prev_record(self):
        for record in self:
            search_domain = [
                ('asc_id', '=', record.asc_id.id),
                '|',
                '&',
                ('from_date', '<=', record.to_date),
                ('to_date', '>=', record.from_date),
                '&',
                ('from_date', '<=', record.from_date),
                ('to_date', '>=', record.to_date),
            ]
            previous_incentive = record.search(search_domain, order='create_date desc', limit=1)
            if previous_incentive.id != record.id:
                return True
            return False

    def button_register_payment(self):
        for record in self:
            if record._is_prev_record():
                raise UserError(_("Previous incentive already exists."))
            incentive_journal = record.env['ir.config_parameter'].sudo().get_param('aisp_incentive.incentive_journal')

            incentive_expense_account = record.env['ir.config_parameter'].sudo().get_param(
                'aisp_incentive.incentive_expense_account')

            if not incentive_journal:
                raise UserWarning(_("Default Incentive Journal not set in Configuration"))
            if not incentive_expense_account:
                raise UserError(_("Default Incentive Expense Account not set in Configuration"))
            for rec in record:
                if rec.state != 'approved':
                    raise UserError("Please approve the incentive first.")
                incentive_amount = rec.total_incentive_amount
                if not incentive_amount:
                    raise UserError(_("There are no incentive_amount to register payment."))

                # journal = record.env['account.journal'].sudo().browse(int(incentive_journal))

                move = record.env['account.move'].create({
                    'journal_id': record.journal_id.id,
                    'name': '/',
                    'state': 'draft',
                    'date': fields.date.today(),
                    'ref': f"Payment for {rec.name}",
                    'line_ids': [(0, 0, {
                        'account_id': rec.debit_account_id.id,
                        'credit': 0,
                        'debit': incentive_amount,
                        'name': rec.name,
                    }), (0, 0, {
                        'account_id': rec.journal_id.default_account_id.id,
                        'credit': incentive_amount,
                        'debit': 0,
                        'name': rec.name,
                    })]
                })
                move.action_post()
                _logger.info('Incentive: %s is posted for ASC: %s' % (rec.name, rec.asc_id.name))
                rec.is_paid = True
                rec.move_id = move.id
                return {
                    'type': 'ir.actions.act_window',
                    'name': _('Journal Entries'),
                    'res_model': 'account.move',
                    'view_mode': 'tree,form',
                    'domain': [('id', '=', move.id)],
                }

    @api.depends('incentive_lines')
    def _compute_total_incentive_amount(self):
        for rec in self:
            rec.total_incentive_amount = 0
            for line in rec.incentive_lines:
                rec.total_incentive_amount += line.incentive_amount

    def action_approve_stage(self):
        if self._is_prev_record():
            raise UserError("Previous incentive already exists.")
        if not self.from_date or not self.to_date or not self.asc_id:
            raise UserError("Please enter From Date and To Date and Area Sales Center(ASC).")
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_incentive'),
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
            if not self.incentive_lines:
                raise UserError("Please generate incentive lines.")
            self._log_approval_history(current_stage, next_stage)
            self.write({
                'is_approved': True,
                'state': 'approved'
            })

    def action_send_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'incentive.send.back.wizard',
            'view_id': self.env.ref('aisp_incentive.send_back_wizard_form_incentive').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_incentive'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)
        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))
        if previous_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'approval_pending'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['aisp.incentive.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'incentive_id': self.id,
            'notes': notes
        })

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            # vals['installment_no'] = self.env['ir.sequence'].next_by_code('aisp.loan.installment.id') or 'New'
            vals['name'] = self.env['ir.sequence'].next_by_code('aisp.incentive.name') or 'New'
        return super(AISPIncentive, self).create(vals)

    def button_incentive(self):
        self.ensure_one()
        self.incentive_lines.unlink()
        if not self.from_date or not self.to_date:
            raise UserError('Please set From Date and To Date')
        aisps = self.env['res.partner'].sudo().search([('asc_id', '=', self.asc_id.id), ('is_aisp', '=', True)])
        order_lines = self.env['sale.order.line'].sudo().search([
            ('order_id.date_order', '>=', self.from_date),
            ('order_id.date_order', '<=', self.to_date),
            ('product_id.is_incentive', '=', True),
            ('order_id.state', '=', 'sale'),
            ('order_id.partner_id', 'in', aisps.ids)
        ])
        order_count = {line.order_id.partner_id.id: line.product_uom_qty for line in order_lines}
        for aisp in aisps:
            # TODO PUSH in LINE NOT COMPUTE
            if order_count.get(aisp.id, 0) > 0:
                a = self.incentive_lines.create(
                    {'name': aisp.name + ' - ' + aisp.aisp_id, 'incentive_id': self.id, 'aisp_id': aisp.id,
                     'sales_quantity': order_count.get(aisp.id, 0)})
