from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class QuotationOrder(models.Model):
    _name = 'cs.quotation.order'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Quotation Order'
    _order = 'name desc'

    name = fields.Char(
        string='Quotation ID',
        default=lambda self: _('New'),
        copy=False, readonly=True, tracking=True
    )
    vendor_id = fields.Many2one(
        'res.partner',
        string='Vendor', required=True, tracking=True
    )
    partner_ref = fields.Char(string='Vendor Reference')
    rfq_id = fields.Many2one(
        'request.for.quotation',
        string='Request For Quotation'
    )
    procurement_method = fields.Selection(related='rfq_id.procurement_method', store=True)
    expected_delivery_date = fields.Date(
        string='Expected Delivery Date', tracking=True
    )
    payment_terms = fields.Char(string='Payment Terms')
    position = fields.Char(string='Position', tracking=True)
    cs_lines = fields.Many2one(
        'comparative.statement', string='CS'
    )
    qo_vender_ids = fields.One2many(
        'cs.quotation.order.vendor',
        'cs_quotation_order_ids',
        string='Quotation Order Vendor'
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),
        ('done', "Approved"),
        ('cancel', 'Cancel'),
    ], default='draft', string='State', tracking=True)
    price_history_ids = fields.One2many(
        'price.history', 'qo_id',
        string='Price History'
    )

    # Computed field to display 'default_evaluation_criteria_ids' from 'request.for.quotation'
    default_evaluation_criteria_ids = fields.Many2many(
        comodel_name='brac.evaluation.criteria',
        string='Default Submission Criteria',
        compute='_compute_default_evaluation_criteria'
    )

    # Computed field to display 'brac_evaluation_id' from 'request.for.quotation'
    brac_evaluation_id = fields.One2many(
        comodel_name='brac.rfq.evaluation.criteria',
        inverse_name='qo_ids',
        string="Evaluation Criteria",
        compute='_compute_brac_evaluation_criteria'
    )
    po_count = fields.Integer(
        string='Purchase Order count',
        default=0,
        compute='compute_po_count',
        store=True
    )
    is_create_po = fields.Boolean(string="Create Purchase Order", default=False)

    def count_po_by_qo_id(self, qo_id) -> int:
        """Count purchase order based on quotation order `ID`"""
        return self.env['purchase.order'].search_count(
            [('quotation_order_id.id', '=', qo_id)]
        )

    @api.depends('is_create_po')
    def compute_po_count(self):
        for rec in self:
            count = self.count_po_by_qo_id(rec.id)
            rec.is_create_po = True if count > 0 else False
            rec.po_count = count

    def action_get_po(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Purchase Order',
            'view_mode': 'tree,form',
            'res_model': 'purchase.order',
            'domain': [('quotation_order_id', '=', self.id)],
            'context': "{'create': False}"
        }

    @api.depends('rfq_id')
    def _compute_default_evaluation_criteria(self):
        for rec in self:
            if rec.rfq_id and rec.rfq_id.default_evaluation_criteria_ids:
                rec.default_evaluation_criteria_ids = rec.rfq_id.default_evaluation_criteria_ids
            else:
                # Assign an empty recordset if no related records found
                rec.default_evaluation_criteria_ids = [(5, 0, 0)]

    @api.depends('rfq_id')
    def _compute_brac_evaluation_criteria(self):
        for rec in self:
            if rec.rfq_id and rec.rfq_id.brac_evaluation_id:
                rec.brac_evaluation_id = rec.rfq_id.brac_evaluation_id
            else:
                # Assign an empty recordset if no related records found
                rec.brac_evaluation_id = [(5, 0, 0)]

    @api.model
    def create(self, vals):
        """ Create a sequence for the quotation model """
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('cs.quotation.order')
        return super(QuotationOrder, self).create(vals)

    # def write(self, vals):
    #     if self.state == 'done':
    #         raise ValidationError("You can't delete Approved Quotation order")
    #     return super(QuotationOrder, self).write(vals)

    def confirm(self):
        for record in self:
            record.state = 'confirm'

    def approved(self):
        for record in self:
            record.state = 'done'

    def cancel(self):
        for record in self:
            record.state = 'cancel'

    def price_negotiation(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Price Negotiation'),
            'res_model': 'price.negotiation',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'default_qo_id': self.id,
            },
        }

    def fa_get_action(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Framework Agreement',
            'res_model': 'framework.agreement',
            'view_mode': 'tree,form',
            'domain': [('quotation_order_id.id', '=', self.id)],
            'context': "{'create': False}"
        }

    def create_fa(self):
        """Generate Framework Agreement with send context
        """
        if self.rfq_id.procurement_method != 'framework_purchase':
            raise ValidationError('You have to choose Framework Purchase in RFQ.')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Framework Agreement'),
            'res_model': 'framework.agreement',
            'target': 'current',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'default_quotation_order_id': self.id,
                'default_rfq_id': self.rfq_id.id,
                'default_vendor_name': self.vendor_id.id,
                'default_line_ids': [
                    (0, 0, {
                        'lot_id': line.lot_id.id,
                        'product_id': line.product_id.id,
                        'specification': line.specification,
                        'product_uom_qty': line.product_qty,
                        'price_unit': line.price_unit,
                        'uom_id': line.unit_of_measure.id,
                        'qo_id': self.id,
                        'qo_line_id': line.id,
                    }) for line in self.qo_vender_ids
                ]

            }
        }

    def create_noal(self):
        """Generate NOAL with send context
        """
        # if self.rfq_id.procurement_method != 'framework_purchase':
        #     raise ValidationError('You have to choose Framework Purchase in RFQ.')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Award Notification Let'),
            'res_model': 'notification.award.letter',
            'target': 'current',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'default_quotation_order_id': self.id,
                'default_rfq_id': self.rfq_id.id,
                'default_vendor_name': self.vendor_id.id,
                'default_line_ids': [
                    (0, 0, {
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.product_qty,
                        'uom_id': line.unit_of_measure.id,
                        'price_unit': line.price_unit,
                    }) for line in self.qo_vender_ids
                ]

            }
        }

    def po_generate(self):
        """Generate Purchase Order with send context
        """
        for rec in self:
            count = self.count_po_by_qo_id(self.id)
            rec.is_create_po = True if count == 0 else False
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate Purchase Order'),
            'res_model': 'purchase.order',
            'target': 'current',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                'default_partner_id': self.vendor_id.id,
                'default_partner_ref': self.partner_ref,
                'default_procurement_method': self.rfq_id.procurement_method,
                'default_rfq_id': self.rfq_id.id,
                'default_quotation_order_id': self.id,
                'default_order_line': [(0, 0, {
                    'lot_id': line.lot_id.id,
                    'requisition_line_id': line.requisition_line_id.id,
                    'product_id': line.product_id.id,
                    # 'specification': line.specification,
                    'product_qty': line.product_qty,
                    'product_uom': line.unit_of_measure.id,
                    'price_unit': line.price_unit,
                    'name': line.specification,
                    'quotation_line_id': line.id,
                }) for line in self.qo_vender_ids],
            }
        }


class FrameworkAgreementExt(models.Model):
    _inherit = 'framework.agreement'

    quotation_order_id = fields.Many2one('cs.quotation.order')


class FrameworkAgreementLine(models.Model):
    _inherit = 'framework.agreement.line'

    qo_id = fields.Many2one('cs.quotation.order', string='Quotation Order')
    qo_line_id = fields.Many2one('cs.quotation.order.vendor', string='Quotation Order Vendor')
