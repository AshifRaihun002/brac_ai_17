from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime


class RequestForQuotationLine(models.Model):
    _name = 'request.for.quotation.line'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Request For Quotation Line'
    _rec_name = 'lot_number'

    rfq_id = fields.Many2one(
        comodel_name='request.for.quotation',
        string="RFQ Reference",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )
    lot_number = fields.Char(
        string='Lot Number',
        readonly=True,
        compute='_compute_lot_number',
        store=True
    )

    product_id = fields.Many2one('product.product', string='Product', required=True, ondelete='restrict')
    specification = fields.Char(string="Specification", readonly=False)
    product_uom_qty = fields.Float(string='Quantity', required=True, tracking=True)
    price_unit = fields.Float(string='Unit Price', compute='_compute_price_unit', required=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom_id', store=True)
    subtotal = fields.Float(string='Subtotal', compute='_compute_subtotal', store=True)
    budget_code = fields.Many2one('crossovered.budget', string='Budget Code', auto_join=True)
    remarks = fields.Text(translate=True)
<<<<<<< HEAD
    specification = fields.Text(string='Specification')

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.lot_number} - {rec.product_id.name}"
=======
    state = fields.Selection([
        ('draft', "Draft"),
        ('confirm', "Confirm"),
        ('approval_pending', "Approval Pending"),
        ('receive', "Received"),
        ('done', "Approved"),
        ('cancel', "Cancel"),
    ], default='draft', string="State", tracking=True, required=True, readonly=True)
>>>>>>> b8490e562ae46e78f5785fa862b6798f1a087e57

    @api.depends('product_uom_qty', 'price_unit')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.product_uom_qty * line.price_unit

    @api.depends('product_id')
    def _compute_price_unit(self):
        for line in self:
            if line.product_id:
                line.price_unit = line.product_id.standard_price
            else:
                line.price_unit = 0.0

    @api.depends('product_id')
    def _compute_uom_id(self):
        for line in self:
            if line.product_id:
                line.uom_id = line.product_id.uom_id.id
            else:
                line.uom_id = False


class RequestForQuotationDeliverySchedule(models.Model):
    _name = 'request.for.quotation.delivery.schedule'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Request For Quotation Delivery Schedule'

    rfq_id = fields.Many2one(
        comodel_name='request.for.quotation',
        string="RFQ Reference",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )
    product_id = fields.Many2one('product.product', string='Product', required=True, ondelete='restrict')
    delivery_qty = fields.Float(string='Delivery Quantity', required=True)
    receive_date = fields.Datetime(string='Receive Date', required=True)
    delivery_place = fields.Many2one('stock.location', string='Delivery Location', auto_join=True)
    source_location = fields.Many2one('stock.location', string='Source Location', auto_join=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom_id', store=True)

    @api.constrains('product_id', 'delivery_qty')
    def _check_product_and_qty(self):
        for schedule in self:
            rfq_line = self.env['request.for.quotation.line'].search([
                ('rfq_id', '=', schedule.rfq_id.id),
                ('product_id', '=', schedule.product_id.id)
            ], limit=1)
            if not rfq_line:
                raise ValidationError(_('The product %s is not listed in the RFQ lines.') % schedule.product_id.name)
            if schedule.delivery_qty > rfq_line.product_uom_qty:
                raise ValidationError(_(
                    'The delivery quantity (%s) for product %s exceeds the available quantity (%s) in the RFQ line.'
                ) % (schedule.delivery_qty, schedule.product_id.name, rfq_line.product_uom_qty))

    @api.depends('product_id')
    def _compute_uom_id(self):
        for line in self:
            if line.product_id:
                line.uom_id = line.product_id.uom_id.id
            else:
                line.uom_id = False


class RequestForQuotation(models.Model):
    _name = 'request.for.quotation'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Request For Quotation'

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    lot_number = fields.Char(string='Lot Number')
    initiator = fields.Many2one('res.users', string='Initiator', default=lambda self: self.env.user, auto_join=True, readonly=True)
    purchase_type = fields.Selection([('local', 'Local'),
                                      ('central', 'Central')],
                                     string='Purchase Type', default='local', required=True)
    department_name = fields.Many2one('hr.department', string='Department', default=lambda self: self.env.user.department_id.id)
    requisition_date = fields.Date(string='Requisition Date', required=True, help='Requisition Date.')
    req_ids = fields.Many2many('brac.purchase.requisition', string='Purchase Requisition', readonly=True)
    budget_code = fields.Many2one('crossovered.budget', string='Budget Code', auto_join=True)
    state = fields.Selection([
        ('draft', "Draft"),
        ('confirm', "Confirm"),
        ('approval_pending', "Approval Pending"),
        ('receive', "Received"),
        ('done', "Approved"),
        ('cancel', "Cancel"),
    ], default='draft', string="State", tracking=True, required=True, readonly=True)

    procurement_method = fields.Selection([('quotation_method', 'Quotation Method'),
                                           ('framework_purchase', 'Framework Purchase'),
                                           ('direct_purchase', 'Direct Purchase'),
                                           ('ltm', 'LTM'),
                                           ('dp-ss', 'DP-SS'),
                                           ('otm', 'OTM'),
                                           ],
                                          string='Procurement Method', tracking=True, required=True)
    remarks = fields.Text(translate=True)

    line_ids = fields.One2many(
        comodel_name='request.for.quotation.line',
        inverse_name='rfq_id',
        string="RFQ Line",
<<<<<<< HEAD
        copy=True, auto_join=True)
=======
        copy=True, auto_join=True, tracking=True)

    tender_committee_id = fields.One2many(comodel_name='tender.committee.formation', inverse_name='rfq_id', string="Tender Committee Formation", copy=False, auto_join=True, tracking=True)
    refq_time_ext_id = fields.One2many(comodel_name='rfq.time.extension', inverse_name='rfq_id', string="RFQ Tine Extensition", copy=False, auto_join=True, tracking=True)

>>>>>>> b8490e562ae46e78f5785fa862b6798f1a087e57
    delivery_schedule_ids = fields.One2many(
        comodel_name='request.for.quotation.delivery.schedule',
        inverse_name='rfq_id',
        string="Delivery Schedules",
        copy=True, auto_join=True)

    rfq_approval_history_ids = fields.One2many(
        comodel_name='rfq.approval.history',
        inverse_name='rfq_id',
        string="Approval History",
        copy=True, auto_join=True)

    brac_evaluation_id = fields.One2many(
        comodel_name='brac.evaluation.criteria',
        inverse_name='rfq_id',
        string="Evaluation Criteria",
        copy=True, auto_join=True
    )
    brac_tender_submission_id = fields.One2many(
        comodel_name='brac.tender.submission.criteria',
        inverse_name='rfq_id',
        string="Tender Submission Criteria",
        copy=True, auto_join=True
    )

    brac_tender_template = fields.One2many(
        comodel_name='brac.tender.template',
        inverse_name='rfq_id',
        string="Tender Template",
        copy=True, auto_join=True)

    procurement_id = fields.Many2one(
        comodel_name='procurement.process',
        string='Procurement Process',
        ondelete='set null'
    )
    stage_id = fields.Many2one(
        "approval.line",
        "Approval Stage",
        copy=False,
        tracking=True,
        default=lambda self: self.env["approval.line"].search(
            [('config_id.approval_type', '=', 'rfq')],
            order="sequence asc",
            limit=1,
        ),
    )

    user_can_approve = fields.Boolean(
        "Can Approve",
        default=False,
        compute="_compute_user_requisition_can_approve",
    )

    is_user_approver = fields.Boolean(
        string='Is User Approver',
        compute='_compute_is_user_approver'
    )

    tender_submission_date = fields.Datetime(string='Tender Submission Date', required=False, default=datetime.today())
    tnder_pendaing_date = fields.Datetime(string='Pending Date')
    offer_validity = fields.Selection(
        [('yse', 'Yes'), ('no', 'NO')],
        string='Offer Validity', required=False
    )
    is_noal = fields.Boolean(
        "Is NOAL",
        default=False)
    is_alternative_offer = fields.Boolean(string="Is Alternative Offer", default=False)

    company_id = fields.Many2one(comodel_name='res.company', readonly=True,
                                 default=lambda self: self.env.user.company_id)
    terms_condition_id = fields.Many2one(string='Terms AND Condition', comodel_name='brac.terms.condition',
                                         compute='_compute_terms_condition_id', readonly=False, store=True)
    description = fields.Html(string='Description', store=True)

    performance_template_id = fields.Many2one(string='Select Ps INFO Template',
                                              comodel_name='performance.security.template', readonly=False, store=True)
    security_description = fields.Html(string='Performance Security Template', store=True)
<<<<<<< HEAD
    recommender = fields.Many2one(string='Recommender', comodel_name='res.users', store=True)
    approver = fields.Many2one(string='Approver', comodel_name='res.users', store=True)
=======

>>>>>>> b8490e562ae46e78f5785fa862b6798f1a087e57


    @api.onchange('performance_template_id')
    def update_security_tem(self):
        for record in self:
            if record.performance_template_id:
                record.security_description = record.performance_template_id.performace_security_template or ""
            else:
                record.security_description = ""

    @api.depends('company_id')
    def _compute_terms_condition_id(self):
        for record in self:
            if record.company_id:
                # Find the terms and conditions record for the current company
                terms_condition = self.env['brac.terms.condition'].search([('company_id', '=', record.company_id.id)],
                                                                          limit=1)
                # Set the terms_condition_id if a matching record is found
                record.terms_condition_id = terms_condition.id if terms_condition else False
            else:
                record.terms_condition_id = False

    @api.onchange('terms_condition_id')
    def update_description(self):
        for record in self:
            if record.terms_condition_id:
                # Directly access the related terms and conditions text
                record.description = record.terms_condition_id.brac_terms_condition or ""
            else:
                record.description = ""

    # tnder documents fees and security money
    tender_doc_fees_money = fields.Float(string="Tender Document Fee", required=False)
<<<<<<< HEAD
    tender_security_amount = fields.Float(string="Tender Security Money")
    advance_amount = fields.Float(string="Advance Amount", required=False)
    tender_see_amount = fields.Float(string="Tender Security Amount")
    noal_template = fields.Html(string='NOAL Template', store=True)

=======
    tender_security_amount= fields.Float(string="Tender Security Money")
    advance_amount= fields.Float(string="Advance Amount", required=False)
    tender_see_amount= fields.Float(string="Tender Security Amount")
    noal_template_id = fields.Many2one(string='Select NOAL Template',comodel_name = 'noal.template', readonly=False, store=True)
    noal_template = fields.Html(string='NOAL Template', store=True)

    #tender commitee Fromation Iformation

    # com_contract = fields.Char(string='Phone')
    # com_email = fields.Char(string='Email')


    @api.onchange('noal_template_id')
    def update_info(self):
        for record in self:
            if record.noal_template_id:
                # Directly access the related terms and conditions text
                record.noal_template = record.noal_template_id.noal_template or ""
            else:
                record.noal_template = ""


>>>>>>> b8490e562ae46e78f5785fa862b6798f1a087e57
    def _compute_user_requisition_can_approve(self):
        for records in self:
            if records.sudo().stage_id.self_approval:
                if self.env.user in records.stage_id.initiator_id:
                    records.sudo().user_can_approve = True
                    return
            else:
                current_sequence = records.stage_id.sequence
                next_stage = self.env['approval.line'].sudo().search(
                    [
                        ("sequence", ">", current_sequence),
                        ("config_id.approval_type", "=", 'purchase_requisition')
                    ],
                    limit=1,
                )
                records.sudo().user_can_approve = (
                        self.env.user
                        in next_stage.approval_template_ids.mapped("user_ids")
                        + next_stage.approval_template_ids.mapped("group_ids.users")
                )

    @api.depends('stage_id.user_ids')
    def _compute_is_user_approver(self):
        for rec in self:
            is_administration = False
            has_approval_access = self.env.user in rec.stage_id.user_ids

            for group in self.env['res.groups'].search([('category_id.name', 'in', ['Administration'])]):
                if self.env.user in group.users:
                    is_administration = True

            rec.is_user_approver = has_approval_access or is_administration

    @api.model
    def create(self, vals):

        # Generate the sequence number
        if vals.get('name', '/') == '/':
            requested_date = datetime.today().date()
            new_seq = self.env['ir.sequence'].next_by_code('request.for.quotation', requested_date) or '/'
            # Add your custom string to the sequence number
            custom_string = 'NOAL-'  # Example custom string
            vals['name'] = new_seq

        # Create the RFQ
        rfq = super(RequestForQuotation, self).create(vals)

        # Log the creation in approval history
        self.env['rfq.approval.history'].create(
            {
                'action_type': 'create',
                'rfq_id': rfq.id,
                # 'from_stage': False,
                'stage_id': rfq.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }
        )
        return rfq

    def add_product_line(self):
        self.line_ids.create({
            'rfq_id': self.ids,
            'product_id': False,  # Default value or required initial value
            'product_uom_qty': 0,
            'uom_id': self.env['uom.uom'].search([], limit=1).id,
            'price_unit': 0,
        })

    @api.model
    def _default_product_id(self):
        return self.env['product.product'].search([], limit=1)

    user_can_approve = fields.Boolean(
        "Can Approve",
        default=False,
        compute="_compute_user_rfq_can_approve",
    )

    # @api.onchange("procurement_method")
    # def _onchange_stage_id(self):
    #     for rec in self:
    #         rec.stage_id = (
    #             self.env["approval.config"].search(
    #                 [('approval_type', '=', 'rfq')],
    #                 limit=1
    #             ).id
    #         )

    def action_approval_cancel(self):
        for records in self:
            if records.state == 'done':
                raise ValidationError("You cannot cancel Approval Data in 'Done' stage")
            records.state = 'cancel'

    def confirm(self):
        for record in self:
            if record:
                record.sudo().write({"state": "confirm"})
            else:
                raise ValidationError(
                    _("Invalid Fields: To Time \nReason: To Time field required to confirm your RFQ"))

    def send_back_note(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('SendBack Note'),
            'res_model': 'sent.back.wizard.rfq',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'rfq_id': self.id,
            },
        }

    def approve_rfq(self):
        for record in self:
            # Validation: Check if there are any product lines in the requisition
            if not record.line_ids:
                raise ValidationError(_("No products added to the requisition. Please add products to proceed."))

            # Validation: Check if the approval config exists
            approval_config = self.env["approval.config"].search([("approval_type", "=", 'rfq')], limit=1)
            if not approval_config:
                raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            current_stage_sequence = record.stage_id.sequence

            # Find the next stage based on the current stage's sequence
            next_stage = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',  # Ensure it's ascending to get the immediate next stage
                limit=1
            )

            # Prepare history data
            history_data = {
                'action_type': 'authorized',
                'rfq_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }

            if next_stage:
                # Check if the next stage is the final stage
                final_stage = approval_config.approval_line_ids.filtered(lambda line: line.is_final())

                # If the next stage is the final stage, mark the requisition as done
                record.write({'stage_id': next_stage.id, 'state': 'approval_pending'})
                record.line_ids.state = 'approval_pending'

                # Create the approval history record
                self.env['rfq.approval.history'].create(history_data)
            elif record.state == 'approval_pending':
                record.write({'state': 'done'})
                record.line_ids.state = 'done'
                self.env['rfq.approval.history'].create(history_data)
            else:
                # If no next stage, raise an error (this should technically not happen)
                raise ValidationError(_("No Approval Remaining"))
<<<<<<< HEAD
=======


class TenderCommitteeFormation(models.Model):
    _name = 'tender.committee.formation'
    # _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Tender Committee Formation'

    rfq_id = fields.Many2one(
        comodel_name='request.for.quotation',
        string="RFQ Reference",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )
    member_type = fields.Selection([
        ('recommender', "Recommender"),
        ('approver', "Approver"),
    ], default='recommender', string="Member Type", required=False)

    request_type = fields.Selection([
        ('internal', "Internal"),
        ('external', "External"),
    ], default='internal', string=" Type", required=False)

    committee_type = fields.Selection([
        ('evaluation_committee', "Evaluation Committee"),
        ('opening_committee', "Opening Committee"),
    ], default='opening_committee', string="Committee Type", required=False)

    recommender = fields.Many2one(string='Recommender', comodel_name='res.users', store=True)
    approver = fields.Many2one(string='Approver', comodel_name='res.users', store=True)
    com_email = fields.Char(string='Email')
    com_contract = fields.Char(string='Phone')

class RfqTimeExtension(models.Model):
    _name='rfq.time.extension'
    _description= 'RFQ Time Extension'

    rfq_id = fields.Many2one(
        comodel_name='request.for.quotation',
        string="RFQ Reference",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )

    correct_submissition_date= fields.Datetime(string='Correct submission Date')
    correct_opening_date = fields.Datetime(string='Correct Opening Date')
    proposal_submission_date= fields.Datetime(string='Proposal Submission Date')
    proposal_opening_date = fields.Datetime(string='Proposal Opening Date')




>>>>>>> b8490e562ae46e78f5785fa862b6798f1a087e57
