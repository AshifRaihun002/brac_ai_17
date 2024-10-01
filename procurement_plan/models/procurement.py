from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime


class ProcurementPlanLine(models.Model):
    _name = 'procurement.plan.line'

    _description = 'Procurement Plan Line'

    procurement_id = fields.Many2one( comodel_name='procurement.plan',
        string="Order Reference",
        required=True, ondelete='cascade', index=True, copy=False)
    product_id = fields.Many2one('product.product', string='Product', required=True)
    product_uom_qty = fields.Float(string='Quantity', required=True)
    price_unit = fields.Float(string='Unit Price', required=True)
    subtotal = fields.Float(string='Subtotal', compute='_compute_subtotal', store=True)

    @api.depends('product_uom_qty', 'price_unit')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.product_uom_qty * line.price_unit


class ProcurementPlan(models.Model):
    _name = 'procurement.plan'
    _inherit = ['mail.thread']
    _description = 'Procurement Plan'


    name = fields.Char(string='Reference', required=True, copy=False, readonly=True, tracking=True, default='/')
    initiator = fields.Many2one('res.users', string='Initiator', auto_join=True)
    fiscal_year = fields.Many2one('account.fiscal.year', string='Fiscal Year')
    date_from = fields.Date(string='Start Date', required=True, help='Start Date, included in the fiscal year.')
    date_to = fields.Date(string='End Date', required=True, help='End Date, included in the fiscal year.')
    state = fields.Selection([
        ('draft', "Draft"),
        ('confirm', "Confirm"),
        ('head_approve', "Head Approve"),
        ('receive', "Received"),
        ('done', "Done"),
    ], default='draft', string="State", tracking=True, required=True, readonly=True)

    line_ids = fields.One2many(
        comodel_name='procurement.plan.line',
        inverse_name='procurement_id',
        string="Procurement Lines",
        copy=True, auto_join=True)

    @api.model
    def create(self, vals):
        requested_date = datetime.today().date()
        # Generate the sequence number
        new_seq = self.env['ir.sequence'].next_by_code('procurement.plan',requested_date) or '/'
        # Add your custom string to the sequence number
        custom_string = 'ProcurementPlan-'  # Example custom string
        vals['name'] = new_seq
        return super(ProcurementPlan, self).create(vals)

    def confirm(self):
        for record in self:
            record.message_post(body="Confirm the requisition.")
        self.write({'state': 'confirm'})

    def head_approval(self):
        for record in self:
            record.message_post(body="Head approved the requisition.")
        self.write({'state': 'head_approve'})

    def add_product_line(self):
        self.line_ids.create({
            'procurement_id': self.id,
            'product_id': False,  # Default value or required initial value
            'product_uom_qty': 0,
            'price_unit': 0,
        })

    @api.model
    def _default_product_id(self):
        return self.env['product.product'].search([], limit=1)

    # stage_id = fields.Many2one(
    #     "approval.config",
    #     "Approval Stage",
    #     copy=False,
    #     # track_visibility="onchange",
    #     group_expand="_read_group_stage_ids",
    #     default=lambda self: self.env["approval.config"].search(
    #         [("approval_type_id", "=", 'HeadApproval')],
    #         order="sequence asc", limit=1
    #     ),
    # )
    approval_type = fields.Selection([("HeadApproval", "Head Approval"),
                                      ("DepartmentApproval", "Department Approval")],
                                     default='HeadApproval',
                                     required=True)
