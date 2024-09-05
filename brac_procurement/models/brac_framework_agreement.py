import re
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime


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

    vendor_name = fields.Many2one('res.partner', string='Vendor Name')
    vendor_address = fields.Char(string='Vendor Address')
    vendor_contract_person = fields.Many2one('res.partner', string='Contract Person')
    vendor_contract_person_email = fields.Char(string='Contract Person Email')
    vendor_contract_person_phone = fields.Char(string='Contract Person Phone')

    line_ids = fields.One2many(
        comodel_name='framework.agreement.line', inverse_name='fp_id',
        string="FP Line", copy=True, auto_join=True, tracking=True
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

    """HTML template replace with dynamic value"""
    def _get_field_value(self, obj, field_path):
        """
        Traverse and get field values even for nested relational fields like
        `line_ids.product_id.name`.
        """
        fields_chain = field_path.split('.')
        current_value = obj

        for field_name in fields_chain:
            if isinstance(current_value, models.Model):
                current_value = getattr(current_value, field_name, '')
            elif isinstance(current_value, list):
                # Handle One2many or Many2many fields by concatenating the relevant values
                current_value = ', '.join([
                    self._get_field_value(rec, '.'.join(fields_chain[fields_chain.index(field_name):]))
                    for rec in current_value
                ])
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

            # Initialize the template to work on
            rendered_template = record.fp_template_id.framework_template or ""

            # Iterate over placeholders and replace them with corresponding field values
            for placeholder in placeholders:
                field_value = self._get_field_value(record, placeholder)

                # Replace the placeholder with the actual field value
                rendered_template = rendered_template.replace(
                    f'{{{{object.{placeholder}}}}}', str(field_value)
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


class FrameworkAgreementLine(models.Model):
    _name = 'framework.agreement.line'
    _description = 'Framework Agreement Line'

    lot_number = fields.Char(
        string='Lot Number',
        readonly=False,
        # compute='_compute_lot_number',
        store=True
    )

    product_id = fields.Many2one('product.product', string='Product', required=True, ondelete='restrict')
    specification = fields.Text(string='Specification')
    product_uom_qty = fields.Float(string='Quantity', required=True, tracking=True)
    price_unit = fields.Float(string='Unit Price', compute='_compute_price_unit', required=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom_id', store=True)
    rfq_line_ids = fields.Binary(compute='compute_rfq_lines')

    fp_id = fields.Many2one(
        comodel_name='framework.agreement',
        string="Framework Agreement",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )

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

    lot_id = fields.Many2one('request.for.quotation.line', string='RFQ LOT', domain="""[('id', 'in', rfq_line_ids)]""")

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.lot_number} - {rec.lot_id.lot_number}"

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
