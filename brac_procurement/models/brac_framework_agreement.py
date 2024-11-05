import re
from datetime import datetime
from markupsafe import Markup

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class FrameworkAgreement(models.Model):
    _name = 'framework.agreement'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Framework Agreement Method'

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    purchaser_name = fields.Char(string='Purchaser Name', default='BRAC AI')
    company_name = fields.Many2one('res.company', string='Company Name')
    company_address = fields.Char(string='Address')
    contract_person_name = fields.Many2one('hr.employee', string='Contract Person')
    designation = fields.Many2one('hr.job', string='Job Position')
    department_name = fields.Many2one(
        'hr.department',
        string='Department',
        default=lambda self: self._get_default_department(),
    )
    extension = fields.Char(string='Extension')
    rfq_id = fields.Many2one('request.for.quotation', string='Request For Quotation')
    phone = fields.Char(string='Phone')
    email = fields.Char(string='Email')
    procurement_method = fields.Selection([
        ('quotation_method', 'Quotation Method'),
        ('framework_purchase', 'Framework Purchase'),
        ('direct_purchase', 'Direct Purchase'),
        ('ltm', 'LTM'),
        ('dp-ss', 'DP-SS'),
        ('otm', 'OTM'),
    ],
        string='Procurement Method', tracking=True, default='framework_purchase', required=True
    )
    contract_date = fields.Date(string='Contract Date', required=True, help='Contract Date.')
    start_date = fields.Date(string='Agreement Start Date', required=True, help='Agreement Start Date.')
    end_date = fields.Date(string='Agreement End Date', required=True, help='Agreement End Date.')
    delivery_validity_period = fields.Integer(
        string='Delivery Validity Purchase Order', required=False,
        help='Delivery Validity Purchase Order.'
    )

    period_type = fields.Selection([
        ('days', "Days"),
        ('months', "Months"),
        ('years', "Years"),
    ], default='days', string="Period", tracking=True, required=False, readonly=False)

    state = fields.Selection([
        ('draft', "Draft"),
        ('confirm', "Confirm"),
        ('approval_pending', "Approval Pending"),
        ('done', "Approved"),
        ('cancel', "Cancel"),
    ], default='draft', string="State", tracking=True, required=True, readonly=True)

    vendor_name = fields.Many2one('res.partner', string='Vendor Name')
    vendor_address = fields.Char(string='Vendor Address')
    vendor_contract_person = fields.Many2one('res.partner', string='Contract Person')
    vendor_contract_person_email = fields.Char(string='Contract Person Email')
    vendor_contract_person_phone = fields.Char(string='Contract Person Phone')

    line_ids = fields.One2many(
        comodel_name='framework.agreement.line', inverse_name='fp_id',
        string="FP Line", copy=True, auto_join=True, tracking=True, ondelete='cascade'
    )

    fp_template_id = fields.Many2one(
        string='Select Framework Template', comodel_name='framework.template', readonly=False, store=True
    )
    fp_template = fields.Html(string='Framework Template', store=True)
    agreement_validity_days = fields.Integer(string='Agreement Validity (Days)', store=True)
    company_id = fields.Many2one(comodel_name='res.company', readonly=True,
                                 default=lambda self: self.env.user.company_id)
    Performance_security = fields.Monetary(
        string='Performance Security value',
        currency_field='currency_id',
        required=True
    )

    # Define the currency field
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.user.company_id.currency_id.id,  # Default to the company's currency (BDT)
        required=True
    )

    fp_approval_history_ids = fields.One2many(
        comodel_name='fp.approval.history',
        inverse_name='fp_id',
        string="Approval History",
        copy=True, auto_join=True)

    witness_ids = fields.One2many(
        comodel_name='witness.person',
        inverse_name='fp_id',
        string="Witness Person",
        copy=True, auto_join=True)

    stage_id = fields.Many2one(
        "approval.line",
        "Approval Stage",
        copy=False,
        tracking=True,
        default=lambda self: self.env["approval.line"].search(
            [('config_id.approval_type', '=', 'fp')],
            order="sequence asc",
            limit=1,
        ),
    )
    payment_term = fields.Html(string='Payment Term', store=True)
    payment_submit_place = fields.Char(
        string='Payment Submit Place',
        default='Brac at 66, bir uttom A K Khandorkar Road, Mohakhalid Dhaka 1212'
    )
    payment_validity = fields.Integer(string='Payment Validity(days)', store=True)
    warranty = fields.Text(string='Warranty', translate=True)
    service_mode = fields.Text(string='Service Mode', translate=True, store=True)

    representative_id = fields.Many2one('hr.employee', string='Company Representative')
    representative_designation_id = fields.Many2one('hr.job', string='Job Position')
    representative_department_id = fields.Many2one(
        'hr.department',
        string='Department')
    v_representative = fields.Char(string='Vendor representative:')
    v_designation = fields.Char(string='Job Position:')
    v_department = fields.Char(string='Department:')
    vendor_company = fields.Char(string='Company Name:')
    is_user_approver = fields.Boolean(
        string='Is User Approver',
        compute='_compute_is_user_approver'
    )
    is_review = fields.Boolean(string='Is Review', default=False)
    # quotation_order_id = fields.Many2one('cs.quotation.order')

    def action_get_po(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Purchase Order',
            'view_mode': 'tree,form',
            'res_model': 'purchase.order',
            'domain': [('framework_agreement_id.id', '=', self.id)],
            'context': "{'create': False}"
        }

    def unlink(self):
        for record in self:
            if record.state != 'draft':
                raise UserError(_("You cannot delete a record that is not in draft state."))

        # Adjusted field name
        self.mapped('line_ids').unlink()

        return super(FrameworkAgreement, self).unlink()

    @api.depends('stage_id.user_ids')
    def _compute_is_user_approver(self):
        for rec in self:
            is_erp_manager = False
            has_approval_access = self.env.user in rec.stage_id.user_ids

            # Check if the current user is in the 'erp_manager' group
            erp_manager_group = self.env.ref('base.group_erp_manager')
            if erp_manager_group and self.env.user in erp_manager_group.users:
                is_erp_manager = True

            rec.is_user_approver = has_approval_access or is_erp_manager

    def po_generate(self):
        """Generate Purchase Order with send context
        """
        def get_req_id(line):
            data = next((
                rfq_line.requisition_id.id for rfq_line in self.rfq_id.line_ids
                if line.product_id.id == rfq_line.product_id.id
            ),
                False
            )
            return data

        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate Purchase Order'),
            'res_model': 'purchase.order',
            'target': 'current',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'default_partner_id': self.vendor_name.id,
                'default_procurement_method': self.rfq_id.procurement_method,
                'default_rfq_id': self.rfq_id.id,
                'default_framework_agreement_id': self.id,
                'default_order_line': [(0, 0, {
                    'framework_agreement_id': self.id,
                    'framework_agreement_line_id': line.id,
                    'lot_id': line.lot_id.id,
                    'requisition_line_id': line.lot_id.requisition_line_id.id,
                    'product_id': line.product_id.id,
                    # 'specification': line.specification,
                    'product_qty': line.product_uom_qty - line.total_po_qty,
                    'product_uom': line.uom_id.id,
                    'price_unit': line.price_unit,
                    'name': line.specification,
                }) for line in self.line_ids],
            }
        }

    @api.onchange('representative_id')
    def _onchange_representative_id(self):
        if self.representative_id:
            # Set the Job Position from the employee's job_id field
            self.representative_designation_id = self.representative_id.job_id

            # Set the Department from the employee's department_id field
            self.representative_department_id = self.representative_id.department_id
        else:
            # Clear the Job Position and Department if no representative is selected
            self.representative_designation_id = False
            self.representative_department_id = False

    """HTML template replace with dynamic value and make table"""

    @staticmethod
    def _render_line_items_table(record, table_line):
        """Generate the HTML table from the line_ids records."""
        if not hasattr(record, table_line):
            return ''
        table_header = """
            <table class="table border table-bordered text-center" border="1">
                <thead>
                    <tr>
                        <th>Lot</th>
                        <th>Item</th>
                        <th>Specification</th>
                        <th>Unit</th>
                        <th>Unit price/Discount on MRP (including VAT & Tax)</th>
                    </tr>
                </thead>
                <tbody>
            """

        table_rows = ""
        for index, line in enumerate(record.line_ids):
            row = f"""
                <tr>
                    <td>{index + 1}</td>
                    <td>{line.product_id.name}</td>
                    <td>{line.specification}</td>
                    <td>{line.uom_id.name}</td>
                    <td>{line.price_unit}</td>
                </tr>
                """
            table_rows += row

        table_footer = """
                </tbody>
            </table>
            """
        return table_header + table_rows + table_footer

    def _get_field_value(self, obj, field_path):
        """
        Traverse and get field values even for nested relational fields like
        `line_ids.product_id.name`.
        """
        fields_chain = field_path.split('.')
        current_value = obj

        for field_name in fields_chain:
            if isinstance(current_value, models.Model):
                # Handle One2many and Many2many fields
                if hasattr(current_value, field_name):
                    next_value = getattr(current_value, field_name)
                    if isinstance(next_value, (list, models.Model)):
                        if len(next_value) > 0 and isinstance(next_value[0], models.Model):
                            # If the field is a One2many or Many2many relation, recursively get the value
                            current_value = ', '.join([
                                self._get_field_value(record,
                                                      '.'.join(fields_chain[fields_chain.index(field_name) + 1:]))
                                for record in next_value
                            ])
                            break
                        else:
                            # Handle non-model list fields, if necessary
                            current_value = ', '.join(map(str, next_value))
                    else:
                        current_value = next_value
                else:
                    current_value = ''
                    break
            elif hasattr(current_value, field_name):
                current_value = getattr(current_value, field_name)
            else:
                current_value = ''
                break

        return current_value

    @api.onchange('fp_template_id')
    def render_template(self):
        """Method to extract placeholders, find corresponding field values, and replace them."""
        for record in self:
            fp_template = record.fp_template_id.framework_template or ""

            # Find all placeholders of the form {{object.field_name}} in the template
            placeholders = re.findall(r'{{\s*object\.(.*?)\s*}}', fp_template)

            # Find all table placeholders of the form {{table.line_field_name}} in the template
            table_placeholders = re.findall(r'{{\s*table\.(.*?)\s*}}', fp_template)

            # Initialize the template to work on
            rendered_template = record.fp_template_id.framework_template or ""

            # Iterate over placeholders and replace them with corresponding field values
            for placeholder in placeholders:
                field_value = self._get_field_value(record, placeholder)

                # Replace the placeholder with the actual field value
                rendered_template = rendered_template.replace(
                    f'{{{{object.{placeholder}}}}}', str(field_value)
                )

            # Iterate over table placeholders and replace them with corresponding table values
            if 'line_ids' in table_placeholders:
                table_html = self._render_line_items_table(record, 'line_ids')

                rendered_template = rendered_template.replace(
                    # here use Markup module to prevent html tag assci value
                    f'{{{{table.line_ids}}}}', Markup(table_html)
                )
            # Save the rendered template to the 'rendered_template' field
            record.fp_template = rendered_template

    """HTML template replace with dynamic value"""

    def _get_default_department(self):
        employee = self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)
        return employee.department_id.id if employee else False

    @api.model
    def create(self, vals):
        # Generate the sequence number
        if vals.get('name', '/') == '/':
            requested_date = datetime.today().date()
            new_seq = self.env['ir.sequence'].next_by_code('framework.agreement', requested_date) or '/'
            # Add your custom string to the sequence number
            custom_string = 'FP-'  # Example custom string
            vals['name'] = new_seq

        # Create the RFQ
        fp = super(FrameworkAgreement, self).create(vals)

        return fp

    @api.onchange('contract_person_name')
    def _onchange_contract_person_name(self):
        if self.contract_person_name:
            # Fetch the company associated with the selected employee
            self.company_name = self.contract_person_name.company_id

            # Set the company's address
            self.company_address = self.contract_person_name.company_id.street

            # Fetch and set the employee's job position (designation)
            self.designation = self.contract_person_name.job_id

            # Fetch and set the employee's department
            self.department_name = self.contract_person_name.department_id
        else:
            # If no employee is selected, clear the related fields
            self.company_name = False
            self.company_address = ''
            self.designation = False
            self.department_name = False

    @api.onchange('vendor_name')
    def _onchange_vendor_name(self):
        if self.vendor_name:
            # Find the first contact person for the selected company
            self.vendor_address = self.vendor_name.street
            contact_person = self.env['res.partner'].search([('parent_id', '=', self.vendor_name.id)], limit=1)
            if contact_person:
                self.vendor_contract_person = contact_person.id
                self.vendor_contract_person_email = contact_person.email
                self.vendor_contract_person_phone = contact_person.phone
            else:
                self.vendor_contract_person = False
                self.vendor_contract_person_email = False
                self.vendor_contract_person_phone = False
        else:
            self.vendor_contract_person = False
            self.vendor_contract_person_email = False
            self.vendor_contract_person_phone = False

    @api.onchange('vendor_contract_person')
    def _onchange_vendor_contract_person(self):
        # Set the selected contact person’s email and phone number
        if self.vendor_contract_person:
            self.vendor_contract_person_email = self.vendor_contract_person.email
            self.vendor_contract_person_phone = self.vendor_contract_person.phone
        else:
            # Clear fields if no contact person is selected
            self.vendor_contract_person_email = False
            self.vendor_contract_person_phone = False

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
                    _("Invalid Fields: To Time \nReason: To Time field required to confirm your Framework Agreement"))

    def review(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Framework Agreement Review'),
            'res_model': 'fa.review.wizard',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'requisition_id': self.id,
            },
        }
        # for record in self:
        #     if record.state == 'approval_pending':
        #         raise ValidationError("You cannot take action Approval Data in 'approval_pending' stage")
        #     elif record.state == 'done':
        #         record.sudo().write({"state": "approval_pending"})
        #         self.env['fp.approval.history'].create({
        #             'fp_id': record.id,
        #             'stage_id': record.stage_id.id,
        #             'user_id': self.env.user.id,
        #             'date': fields.Datetime.now(),
        #             'action_type': 'review',  # This could vary depending on your workflow
        #             'note': _("Record sent back for review.")
        #         })
        #
        #     else:
        #         raise ValidationError(
        #             _("Invalid Fields: To Time \nReason: To Time field required to confirm your Framework Agreement"))

    def approve_fp(self):
        for record in self:
            # Validation: Check if there are any product lines in the requisition
            if not record.line_ids:
                raise ValidationError(
                    _("No products added to the Framework Agreement. Please add products to proceed."))

            # Validation: Check if the approval config exists
            approval_config = self.env["approval.config"].search([("approval_type", "=", 'fp')], limit=1)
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
                'fp_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }

            if next_stage and self.env.user in record.stage_id.user_ids:
                # Check if the next stage is the final stage
                final_stage = approval_config.approval_line_ids.filtered(lambda line: line.is_final())

                # If the next stage is the final stage, mark the requisition as done
                record.write({'stage_id': next_stage.id, 'state': 'approval_pending'})
                # record.line_ids.state = 'approval_pending'

                # Create the approval history record
                self.env['fp.approval.history'].create(history_data)
            elif next_stage and self.env.user not in next_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            elif record.state == 'approval_pending':
                record.write({'state': 'done'})
                # record.line_ids.state = 'done'
                self.env['fp.approval.history'].create(history_data)
            else:
                # If no next stage, raise an error (this should technically not happen)
                raise ValidationError(_("No Approval Remaining"))

    def send_back_note(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Send Back Note'),
            'res_model': 'sent.back.wizard.fp',  # The wizard model name remains the same
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                # 'default_model_name': self._name,  # Pass the model name dynamically
                'fp_id': self.id,  # Pass the current record ID dynamically
            },
        }


class FrameworkAgreementLine(models.Model):
    _name = 'framework.agreement.line'
    _description = 'Framework Agreement Line'

    lot_number = fields.Char(
        string='Lot Number',
        readonly=False,
        # compute='_compute_lot_number',
        store=True
    )
    lot_id = fields.Many2one(
        'request.for.quotation.line', string='RFQ LOT', domain="""[('id', 'in', rfq_line_ids)]"""
    )
    rfq_id = fields.Many2one('request.for.quotation', string='Request for Quotation')

    product_id = fields.Many2one('product.product', string='Product', required=True, ondelete='restrict')
    specification = fields.Text(string='Specification')
    product_uom_qty = fields.Float(string='Quantity', required=True, tracking=True)
    price_unit = fields.Float(string='Unit Price', required=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom_id', store=True)
    rfq_line_ids = fields.Binary(compute='compute_rfq_lines')
    # qo_id = fields.Many2one('cs.quotation.order', string='Quotation Order')
    # qo_line_id = fields.Many2one('cs.quotation.order.vendor', string='Quotation Order Vendor')
    fp_id = fields.Many2one(
        comodel_name='framework.agreement',
        string="Framework Agreement",
        required=True,
        ondelete='restrict',
        index=True,
        copy=False
    )
    purchase_order_line_ids = fields.One2many('purchase.order.line', 'framework_agreement_line_id')
    total_po_qty = fields.Float(string='PO Quantity', compute='compute_total_po_qty', store=True)

    def unlink(self):
        for record in self:
            if record.fp_id.is_review:
                raise UserError("You cannot delete this record as it is under review.")
        return super(FrameworkAgreementLine, self).unlink()

    @api.depends('purchase_order_line_ids.product_qty', 'purchase_order_line_ids.order_id.state')
    def compute_total_po_qty(self):
        for rec in self:
            rec.total_po_qty  = sum(line.product_qty for line in rec.purchase_order_line_ids if line.order_id.state != 'cancel')

    @api.depends('product_id')
    def _compute_uom_id(self):
        for line in self:
            if line.product_id:
                line.uom_id = line.product_id.uom_id.id
            else:
                line.uom_id = False

    # def _compute_display_name(self):
    #     for rec in self:
    #         rec.display_name = f"{rec.lot_id.lot_number}-{rec.product_id.name}"

    @api.depends('fp_id.rfq_id')
    def compute_rfq_lines(self):
        for rec in self:
            rec.rfq_line_ids = list(
                set(rec.fp_id.rfq_id.line_ids.mapped('id')) -
                set(rec.fp_id.line_ids.filtered(lambda line: line.id != rec.id).mapped('lot_id.id'))
            )

    @api.onchange('lot_id')
    def onchange_lot_id(self):
        for line in self:
            line.product_id = line.lot_id.product_id.id
            line.product_uom_qty = line.lot_id.product_uom_qty
            line.uom_id = line.lot_id.product_id.uom_id
            line.specification = line.lot_id.specification
            line.price_unit = line.lot_id.price_unit

    def unlink(self):
        for record in self:
            if record.fp_id.state != 'draft':
                raise UserError(_("You cannot delete a record that is not in draft state."))

        # Adjusted field name for the One2many relationship
        self.mapped('line_ids').unlink()

        return super(FrameworkAgreementLine, self).unlink()

class FrameworkApproval(models.Model):
    _name = 'fp.approval.history'
    _rec_name = 'fp_id'
    _description = 'Approval History'

    date = fields.Datetime('Date', default=fields.Datetime.now)
    stage_id = fields.Many2one('approval.line', string='Approval Stage')
    user_id = fields.Many2one('res.users', 'Action Taken By', default=lambda self: self.env.user)
    action_type = fields.Selection(
        [
            ('authorized', 'Authorized'),
            ('sent_back', 'Sent Back'),
            ('review', 'Review')
        ],
        required=True
    )
    fp_id = fields.Many2one(
        comodel_name='framework.agreement',
        string="Framework Purchase",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False)
    note = fields.Text('Note', translate=True)


class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('fp', 'FP')], ondelete={'fp': 'set default'})


class WitnessPerson(models.Model):
    _name = 'witness.person'
    _description = 'Witness Person'

    partner_id = fields.Many2one('hr.employee', string='Witness Person')
    designation = fields.Many2one('hr.job', string='Job Position')
    witness_type = fields.Selection(
        [('self', 'Self'), ('vendor', 'Vendor'), ],
        string='Procurement Method',
        tracking=True, default='self', required=True
    )
    fp_id = fields.Many2one(
        comodel_name='framework.agreement',
        string="Framework Agreement",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )

    @api.onchange('partner_id')
    def _onchange_person_name(self):
        if self.partner_id:
            # Fetch and set the employee's job position (designation)
            self.designation = self.partner_id.job_id
            # Fetch and set the employee's department
        else:
            # If no employee is selected, clear the related fields
            self.designation = False
