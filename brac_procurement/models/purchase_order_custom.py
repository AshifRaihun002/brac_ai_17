import re
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime
from markupsafe import Markup


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'
    _description = 'Purchase Order Modification For Brac'

    procurement_method = fields.Selection([('quotation_method', 'Quotation Method'),
                                           ('framework_purchase', 'Framework Purchase'),
                                           ('direct_purchase', 'Direct Purchase'),
                                           ('ltm', 'LTM'),
                                           ('dp-ss', 'DP-SS'),
                                           ('otm', 'OTM'),
                                           ],
                                          string='Procurement Method', tracking=True, required=True)

    purchase_type = fields.Selection(
        [('local', 'Local'),
         ('central', 'Central')],
        string='Purchase Type',
        default='local',
        required=True
    )

    delivery_days = fields.Integer(string="Delivery Days", store=True)
    payment_days = fields.Integer(string="Payment Days", store=True)
    delivery_place = fields.Char(string="Delivery Place", store=True)
    company_person_id = fields.Many2one(
        'hr.employee', string='Company Contract Person', tracking=True, store=True
    )

    period_type = fields.Selection([
        ('days', "Days"),
        ('months', "Months"),
        ('years', "Years"),
    ], default='days', string="Period", tracking=True, required=False, readonly=False)

    terms_and_condition_id = fields.Many2one(
        'po.terms.condition', string="Purchase Terms & Condition", store=True, tracking=True
    )
    description = fields.Html(string='Description', store=True)

    po_approval_history_ids = fields.One2many(
        comodel_name='po.approval.history',
        inverse_name='po_id',
        string="Approval History",
        copy=True, auto_join=True
    )

    stage_id = fields.Many2one(
        "approval.line",
        "Approval Stage",
        copy=False,
        tracking=True,
        default=lambda self: self.env["approval.line"].search(
            [('config_id.approval_type', '=', 'po')],
            order="sequence asc",
            limit=1,
        ),
    )

    title = fields.Text(string="Title")
    body = fields.Text(string="Message body")

    """HTML template replace with dynamic value and make table"""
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
                                self._get_field_value(
                                    record, '.'.join(fields_chain[fields_chain.index(field_name) + 1:])
                                ) for record in next_value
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

    @api.onchange('terms_and_condition_id')
    def update_description(self):
        """Method to extract placeholders, find corresponding field values, and replace them."""
        for record in self:
            template_string = record.terms_and_condition_id.purchase_terms_condition or ""

            # Find all placeholders of the form {{object.field_name}} in the template
            placeholders = re.findall(r'{{\s*object\.(.*?)\s*}}', template_string)

            # Iterate over placeholders and replace them with corresponding field values
            for placeholder in placeholders:
                field_value = self._get_field_value(record, placeholder)

                # Replace the placeholder with the actual field value
                template_string = template_string.replace(
                    f'{{{{object.{placeholder}}}}}', str(field_value)
                )
            # Save the rendered template to the 'rendered_template' field
            record.description = template_string

    """HTML template replace with dynamic value"""

    def approve_po(self):
        for record in self:
            # Validation: Check if there are any product lines in the requisition
            if not record.order_line:
                raise ValidationError(
                    _("No products added to the Framework Agreement. Please add products to proceed."))

            # Validation: Check if the approval config exists
            approval_config = self.env["approval.config"].search([("approval_type", "=", 'po')], limit=1)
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
                'po_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }

            if next_stage:
                # Check if the next stage is the final stage
                final_stage = approval_config.approval_line_ids.filtered(lambda line: line.is_final())

                # If the next stage is the final stage, call `button_confirm` instead of just writing the state
                record.write({'stage_id': next_stage.id})
                record.order_line.state = 'draft'
                # if next_stage == final_stage:
                #     record.button_confirm()  # Call the parent class method for final approval
                # else:
                #     # If not final, move to the next stage
                #     record.write({'stage_id': next_stage.id, 'state': 'draft'})

                # Create the approval history record
                self.env['po.approval.history'].create(history_data)
            elif record.state == 'draft':
                # Call the parent class's button_confirm method if there's no next stage and it's in draft state
                record.button_confirm()

                # Create the approval history record
                self.env['po.approval.history'].create(history_data)
            else:
                # If no next stage, raise an error (this should technically not happen)
                raise ValidationError(_("No Approval Remaining"))


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    req_ids = fields.Many2one(
        'brac.purchase.requisition', string='Requisition',
        default=lambda self: self.env.context.get('requisition_ids')
    )

    requisition_line_ids = fields.Many2one('brac.purchase.requisition.line', string='Requisition Lines')
    lot_no = fields.Char(string='Lot Number')
    specification = fields.Text(string='Specification')

    product_domain_ids = fields.Many2many('product.product', compute='_compute_product_domain')

    @api.onchange('req_ids')
    def _compute_product_domain(self):
        if self.req_ids:
            # Gather all product_ids from the requisition lines
            product_ids = self.req_ids.mapped('line_ids.product_id').ids
            self.product_domain_ids = [(6, 0, product_ids)]
        else:
           # No requisition IDs means no products should be available
            # self.product_domain_ids = [(6, 0, [])]
           #No requisition IDs means show all products
            self.product_domain_ids = [(6, 0, self.env['product.product'].search([]).ids)]

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id and self.req_ids:
            # Fetch requisition lines for the selected product
            req_line = self.req_ids.line_ids.filtered(lambda l: l.product_id == self.product_id)
            if req_line:
                # Update specification and product_qty based on requisition line
                self.specification = req_line[0].specification or ''  # Replace with your field
                self.product_qty = req_line[0].product_uom_qty
                self.price_unit = req_line[0].price_unit
            else:
                # Clear fields if no matching requisition line is found
                self.specification = ''
                self.product_qty = 0.0
        else:
            # Clear fields if no product or req_ids
            self.specification = ''
            self.product_qty = 0.0


class PurchaseOrderApproval(models.Model):
    _name = 'po.approval.history'
    _rec_name = 'po_id'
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
    po_id = fields.Many2one(
        comodel_name='purchase.order',
        string="Purchase Order",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False)
    note = fields.Text('Note', translate=True)

class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('po', 'PO')], ondelete={'po': 'set default'})

