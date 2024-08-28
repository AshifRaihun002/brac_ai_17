from odoo import api, fields, models, _
from datetime import datetime


class NoalTemplate(models.Model):
    _name='noal.template'
    _inherit = ['mail.thread']
    _description = 'NOAL Template'

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, default='/')
    company_id = fields.Many2one('res.company',string='Select Company')
    noal_template_type = fields.Selection([
            ('qm', "QM"),
            ('ltm', "LTM"),
            ('dd', "DD"),
            ('dp', "DP"),
            ('fp', "FP"),
        ], default='ltm', string="NOAL Template Type", required=True)
    noal_template = fields.Html('NOAL Template', help="This field is used to set NOAL Template",store=True)


class NotificationAwardLetter(models.Model):
    _name='notification.award.letter'
    _inherit= ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Award Notification Letter'


    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    initiator = fields.Many2one('res.users', string='Initiator', default=lambda self: self.env.user, auto_join=True, readonly=True)
    rfq_id = fields.Many2one(
        comodel_name='request.for.quotation',
        string="RFQ Reference",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )
    company_id = fields.Many2one(comodel_name='res.company', readonly=True, default=lambda self: self.env.user.company_id)
    date = fields.Date(string='Date:', required=True,default=datetime.today(), )
    to = fields.Char(string='TO')

    line_ids = fields.One2many(
        comodel_name='notification.award.letter.line',
        inverse_name='notification_aw_id',
        string="NOAL ID",
        copy=True, auto_join=True, tracking=True)

    # def create(self, vals):
    #     # Generate the sequence number
    #     if vals.get('name', '/') == '/':
    #         requested_date = datetime.today().date()
    #         new_seq = self.env['ir.sequence'].next_by_code('notification.award.letter', requested_date) or '/'
    #         # Add your custom string to the sequence number
    #         custom_string = 'NOAL-'  # Example custom string
    #         vals['name'] = new_seq

    @api.model
    def create(self, vals):
        # Generate the sequence number
        if vals.get('name', '/') == '/':
            requested_date = datetime.today().date()
            new_seq = self.env['ir.sequence'].next_by_code('notification.award.letter', requested_date) or '/'
            # Add your custom string to the sequence number
            vals['name'] = new_seq

        # Create the requisition
        notificatio_award = super(NotificationAwardLetter, self).create(vals)

        return notificatio_award


class NotificationAwardLetterLine(models.Model):
    _name = 'notification.award.letter.line'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Notification Award Letter Line'

    notification_aw_id = fields.Many2one(
        comodel_name='notification.award.letter',
        string="NOAL Ref",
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

    lot_number = fields.Char(string='Lot Number')
    product_id = fields.Many2one('product.product', string='Product', required=True, ondelete='restrict')
    product_uom_qty = fields.Float(string='Quantity', required=True, tracking=True)
    uom_id = fields.Many2one('uom.uom', string='UOM', compute='_compute_uom_id', store=True)
    price_unit = fields.Float(string='Unit Price', compute='_compute_price_unit', required=True)
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, default=lambda self: self._default_currency_id())
    subtotal = fields.Float(string='Subtotal', compute='_compute_subtotal', store=True)
    # budget_code = fields.Many2one('crossovered.budget', string='Budget Code', auto_join=True)
    other_cost_name = fields.Char(string='Other Cost Name', tracking = True)
    other_cost = fields.Float(string="Other Cost", tracking = True)
    grand_total = fields.Float(string="Grand Total(subtotal+other cost)", compute= '_compute_grand_total', tracking = True)
    remarks = fields.Text(translate=True)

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

    @api.depends('subtotal','other_cost')
    def _compute_grand_total(self):
        for line in self:
            line.grand_total = line.subtotal + line.other_cost

    def _default_currency_id(self):
        return self.env.user.company_id.currency_id
