from odoo import api, fields, models, _
from datetime import timedelta, datetime
from odoo.exceptions import ValidationError, UserError
from dateutil.relativedelta import relativedelta


class InheritAisp(models.Model):
    _inherit = 'res.partner'

    loan_ids = fields.One2many(string="Loans", comodel_name='aisp.loan', inverse_name='aisp_id', readonly=True)
    installment_ids = fields.One2many(string="Installments", comodel_name='aisp.installment', inverse_name='aisp_id',
                                      readonly=True)
    has_due_installment = fields.Boolean(string='Has Due Installment', default=False, readonly=True,
                                         compute='_compute_has_due')
    loan_sale_order_id = fields.Many2one('sale.order', string="Loan Sale Orders")


    @api.depends('installment_ids.status')
    def _compute_has_due(self):
        for rec in self:

            installments = self.env['aisp.installment'].search([('aisp_loan_id', 'in', self.loan_ids.ids)]).filtered(
                lambda i: i.status == 'due')
            if installments:
                rec.has_due_installment = True
                rec.loan_sale_order_id = installments[0].aisp_loan_id.sale_order_id
            else:
                rec.has_due_installment = False
                rec.loan_sale_order_id = None

class AispLoan(models.Model):
    _name = 'aisp.loan'
    _description = 'aisp loan management'
    _inherit = ['portal.mixin', 'product.catalog.mixin', 'mail.thread', 'mail.activity.mixin', 'utm.mixin']
    _order = 'sequence, id desc'

    name = fields.Char(string="Ref", readonly=True, default='New', required=True, copy=False)
    aisp_id = fields.Many2one("res.partner", string="AISP Name", domain="""[('is_aisp','=',True)]""")
    aisp_brac_id = fields.Char(string="AISP ID", related='aisp_id.aisp_id')
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)')
    region_id = fields.Many2one('misl.region', related='asc_id.region_id', string='Region', store=True)
    zone_id = fields.Many2one('misl.zone', related='asc_id.zone_id', string='Zone', store=True)
    asc_code = fields.Char('ASC Code', related='asc_id.code')
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    fathers_name = fields.Char(string="Father's/Husband's Name", related='aisp_id.father_name')
    mothers_name = fields.Char(string="Mother's Name", related='aisp_id.mother_name')
    mobile = fields.Char(string="Mobile", related='aisp_id.mobile')
    nid_no = fields.Char(string="NID NO.", related='aisp_id.nid')
    union_id = fields.Many2one('misl.union', string='Union', related='aisp_id.union_id')
    thana_id = fields.Many2one('misl.thana', related='aisp_id.thana_id', string='Thana')
    district_id = fields.Many2one('misl.district', related='aisp_id.district_id', string='District')
    # division_id = fields.Many2one('misl.division', related='aisp_id.division_id', string='Division')
    aisp_emp_type = fields.Selection([('old', 'Old'), ('new', 'New')])
    package_price_total = fields.Float(string="Total Price of Package", compute="_compute_package_price_total")
    advance_deposit = fields.Float(string="Advance Deposit (For this requisition)",
                                   related='requisition_id.advanced_amount')
    total_advance_remaining = fields.Float(string='Total Advance Remaining', compute="_compute_total_advance_remaining")
    loan_amount = fields.Float(string="Loan Amount")
    installment_amount = fields.Float(string='Installment Amount', compute='compute_installment_amount', store=True)
    paid_amount = fields.Float(string='Paid amount', compute='compute_paid_amount', store=True)
    remaining_amount = fields.Float(string='Remaining amount', compute='compute_remaining_amount', store=True)

    loan_purpose = fields.Char(string="Purpose of Loan")
    id_no = fields.Char(string="ID No.", related="aisp_id.aisp_id")
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved'),
                              ('canceled', 'Canceled')],
                             string='State', readonly=True, default='draft', tracking=True)
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'aisp_loan')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_loan')
        ], order='sequence', limit=1).id, help="Current approval stage.")
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the approval process is fully approved.")
    approval_history_line_ids = fields.One2many('aisp.loan.approval.history', 'loan_id',
                                                string="Approval History")

    order_line_ids = fields.One2many("loan.order.line", "aisp_loan_id")
    installment_category = fields.Selection([('monthly', 'Monthly'), ('weekly', 'Weekly')],
                                            string='Installment Category', default='monthly', required=True)
    installment_line_ids = fields.One2many("aisp.installment", "aisp_loan_id", required=True)
    installment_qty = fields.Integer(string="Number of Installments", required=True)
    extra_description = fields.Text(string="Description")
    start_month = fields.Selection([('1', 'January'), ('2', 'February'), ('3', 'March'), ('4', 'April'),
                                    ('5', 'May'), ('6', 'June'), ('7', 'July'), ('8', 'August'),
                                    ('9', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December')],
                                   string="Start Month")
    date = fields.Date(string='Installment Start Date', required=True)
    due_day = fields.Integer(string='Due Day', required=True, default=10.0)
    sale_order_id = fields.Many2one('sale.order', string="Sale Order", readonly=True)
    requisition_id = fields.Many2one('sales.requisition', string="Requisition", readonly=True)
    invoice_id = fields.Many2one('account.move', string="Invoice", readonly=True)
    is_settled = fields.Boolean(compute='compute_is_settled', store=True, string='Settled')

    @api.depends('loan_amount', 'paid_amount', 'remaining_amount')
    def compute_is_settled(self):
        for rec in self:
            rec.is_settled = rec.loan_amount == rec.paid_amount or rec.remaining_amount == 0

    @api.constrains('installment_qty')
    def check_installment_qty(self):
        for rec in self:
            if rec.installment_qty > 12:
                raise ValidationError(_("Installment Qty can not be greater than 12."))

    @api.onchange('aisp_id')
    def onchange_aisp_id(self):
        for rec in self:
            if rec.aisp_id:
                rec.asc_id = rec.aisp_id.asc_id
            else:
                rec.asc_id = None

    @api.constrains('loan_amount')
    def _check_loan_amount(self):
        if self.loan_amount <= 0:
            raise UserError('Please Enter a valid Loan amount')

    @api.constrains('installment_qty')
    def _check_installment(self):
        if self.installment_qty <= 0:
            raise UserError('Please Enter a valid Number of installment')

    @api.constrains('due_day')
    def _check_due_day(self):
        if self.due_day <= 0:
            raise UserError('Please Enter a Due Date')

    @api.depends('order_line_ids.price_subtotal')
    def _compute_package_price_total(self):
        self.package_price_total = sum(line.price_subtotal for line in self.order_line_ids)

    @api.constrains('loan_amount')
    def _check_loan_amount(self):
        for rec in self:
            if rec.loan_amount > rec.package_price_total or rec.loan_amount < 0.00:
                raise ValidationError(
                    _("Installment amount should not be greater than the total invoice amount or less than 0.00!"))

    @api.depends('aisp_id')
    def _compute_total_advance_remaining(self):
        for rec in self:
            advance_records = self.env['brac.advance.management'].search(
                [('aisp_id', '=', rec.aisp_id.id), ('state', '=', 'approved')])
            rec.total_advance_remaining = sum(advance_records.mapped('remaining_amount'))

    @api.depends('loan_amount', 'installment_qty')
    def compute_installment_amount(self):
        for rec in self:
            if rec.installment_qty == 0:
                rec.installment_amount = 0

            else:
                rec.installment_amount = round(rec.loan_amount / rec.installment_qty, 2)

    @api.depends('installment_line_ids.status', 'installment_line_ids.amount')
    def compute_paid_amount(self):
        for rec in self:
            rec.paid_amount = sum(
                rec.installment_line_ids.filtered(lambda line: line.status == 'paid').mapped('amount'))

    @api.depends('loan_amount', 'paid_amount')
    def compute_remaining_amount(self):
        for rec in self:
            rec.remaining_amount = rec.loan_amount - rec.paid_amount

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("aisp.loan")
        values['name'] = sequence

        res = super(AispLoan, self).create(values)
        return res

    def button_asm(self):
        for record in self:
            if record.state == 'draft':
                record.state = 'asm'

        self.message_post(body=_(f'State changed to Area Sales Manager by {self.env.user.name}.'))

    def button_rsm(self):
        for record in self:
            if record.state == 'asm':
                record.state = 'rsm'

        self.message_post(body=_(f'State changed to Regional Sales Manager by {self.env.user.name}.'))

    def action_due(self, loan_id=False):
        if loan_id:
            for rec in loan_id.filtered(lambda l: l.state == 'draft' and l.due_date < fields.Date.today()):
                rec.status = 'due'
                rec.aisp_id._compute_has_due()
        for rec in self.env['aisp.installment'].search(
                [('status', '=', 'draft'), ('aisp_loan_id.state', '=', 'approved'),
                 ('due_date', '<', fields.Date.today())]):
            rec.status = 'due'
            rec.aisp_loan_id.aisp_id._compute_has_due()

    def action_approve_stage(self):
        self.ensure_one()
        if not self.installment_line_ids:
            raise UserError("Please generate installment lines.")
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_loan'),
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
            self.requisition_id.loan_id = self.id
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
            'res_model': 'loan.send.back.wizard',
            'view_id': self.env.ref('brac_loan.send_back_wizard_form_loan').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_loan'),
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
        self.env['aisp.loan.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'loan_id': self.id,
            'notes': notes
        })

    def button_installment(self):
        self.ensure_one()
        self.installment_line_ids.unlink()
        if self.due_day <= 0:
            raise UserError('Due Day must be greater than zero.')
        start_date = self.date
        if self.installment_qty and self.loan_amount > 0:
            installment_amount = self.loan_amount / self.installment_qty
            for i in range(self.installment_qty):
                sequence = self.name + '/' + 'INS-%03d' % (i + 1)
                if self.installment_category == 'monthly':
                    end_date = start_date + relativedelta(months=1)
                else:
                    end_date = start_date + timedelta(days=7)
                due_date = start_date + timedelta(days=self.due_day)
                self.installment_line_ids.create({
                    'name': sequence,
                    'from_date': start_date,
                    'to_date': end_date,
                    'due_date': due_date,
                    'amount': installment_amount,
                    'aisp_loan_id': self.id,
                })
                start_date = end_date

    def create_invoice(self):
        installment_vals = {
            'partner_id': self.aisp_id.id,
            'installment_amount': self.loan_amount,
            'installment_qty': self.installment_qty,
            'installment_start_date': self.date,
            'due_day': self.due_day,
            "move_type": 'out_invoice',
            'installment_line_ids': [(0, 0, {
                'name': line.name,
                'from_date': line.from_date,
                'to_date': line.to_date,
                'amount': line.amount,
            }) for line in self.installment_line_ids],
            'invoice_line_ids': [(0, 0, {
                'product_id': product_line.product_id.id,
                'quantity': product_line.product_qty,
                'product_uom_id': product_line.product_uom_id.id,
                'price_unit': product_line.price_unit,
                'tax_ids': False,
                'price_subtotal': product_line.price_subtotal,
            }) for product_line in self.order_line_ids]
        }

        invoice = self.env['account.move'].create(installment_vals)

        self.sudo().message_post(
            body=_(
                f"%s has been created by {self.env.user.name}..",
                invoice._get_html_link(),
            )
        )

        return {
            'name': 'Invoice',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': invoice.id,
        }

    def create_sales_order(self):
        order_line_vals = [(0, 0, {
            'product_id': line.product_id.id,
            'product_uom_qty': line.product_qty,
            'price_unit': line.price_unit,
        }) for line in self.order_line_ids]

        sale_order_vals = {
            'partner_id': self.aisp_id.id,
            'aisp_loan_id': self.id,
            'order_line': order_line_vals,
        }

        sale_order = self.env['sale.order'].create(sale_order_vals)
        self.message_post(body=_(f'Sale order created by {self.env.user.name}.'))

        self.write({'sale_order_id': sale_order.id})
        return {
            'name': 'Sale Order',
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'view_mode': 'form',
            'res_id': sale_order.id,
        }
