import base64
from datetime import datetime
from base64 import b85decode
from odoo import models


from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError


class NoalTemplate(models.Model):
    _name = 'noal.template'
    _inherit = ['mail.thread']
    _description = 'NOAL Template'

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, default='/')
    company_id = fields.Many2one('res.company', string='Select Company')
    noal_template_type = fields.Selection([
        ('qm', "QM"),
        ('ltm', "LTM"),
        ('dd', "DD"),
        ('dp', "DP"),
        ('fp', "FP"),
    ], default='ltm', string="NOAL Template Type", required=True)
    noal_template = fields.Html('NOAL Template', help="This field is used to set NOAL Template", store=True)


class NotificationAwardLetter(models.Model):
    _name = 'notification.award.letter'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = 'Award Notification Letter'

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    initiator = fields.Many2one('res.users', string='Initiator', default=lambda self: self.env.user, auto_join=True,
                                readonly=True)
    rfq_id = fields.Many2one(
        comodel_name='request.for.quotation',
        string="RFQ Reference",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False
    )
    company_id = fields.Many2one(comodel_name='res.company', readonly=True,
                                 default=lambda self: self.env.user.company_id)
    date = fields.Date(string='Date:', required=True, default=datetime.today(), )
    to = fields.Char(string='Mail TO')

    line_ids = fields.One2many(
        comodel_name='notification.award.letter.line',
        inverse_name='notification_aw_id',
        string="NOAL ID",
        copy=True, auto_join=True, tracking=True)

    ps_number = fields.Char(string='Performance Security No')
    ps_date = fields.Datetime(string='Performance Security Date')
    ps_amount = fields.Float(string='Performance Security Amount')

    state = fields.Selection([
        ('draft', "Draft"),
        ('accept', "Accept"),
        ('reject', "Rejected"),
    ], default='draft', string="State", tracking=True, required=True, readonly=True)

    template_doc = fields.Html('NOAL Dcoument', help="This field is used to set NOAL Template", store=True)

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

    # def action_send_email(self):
    #     self.ensure_one()
    #     template = self.env.ref('brac_procurement.notification_award_letter_email_template')
    #     if not template:
    #         raise UserError("Email template not found!")
    #
    #     # Send email
    #     template.send_mail(self.id, force_send=True)
    #     self.state = 'accept'
    #     # Compose the context for the email compose wizard
    #     context = dict(self.env.context or {})
    #     context.update({
    #         'default_model': 'notification.award.letter',
    #         'default_res_ids': self.ids,
    #         'default_template_id': template.id,
    #         'default_composition_mode': 'comment',
    #         'default_email_layout_xmlid': "mail.mail_notification_layout_with_responsible_signature",
    #         'mark_rfq_as_sent': True,
    #     })
    #
    #     # Define the action for opening the email compose wizard
    #     return {
    #         'name': 'Compose Email',
    #         'type': 'ir.actions.act_window',
    #         'view_mode': 'form',
    #         'res_model': 'mail.compose.message',
    #         'views': [(self.env.ref('mail.email_compose_message_wizard_form').id, 'form')],
    #         'view_id': self.env.ref('mail.email_compose_message_wizard_form').id,
    #         'target': 'new',
    #         'context': context,
    #     }

    def action_send_email(self):
        self.ensure_one()
        template = self.env.ref('brac_procurement.notification_award_letter_email_template')
        if not template:
            raise UserError("Email template not found!")

        # Compose the context for the email compose wizard
        context = dict(self.env.context or {})
        context.update({
            'default_model': 'notification.award.letter',
            'default_res_ids': self.ids,
            'default_template_id': template.id,
            'default_composition_mode': 'comment',
            'default_email_layout_xmlid': "mail.mail_notification_layout_with_responsible_signature",
            'mark_rfq_as_sent': True,
        })

        # Define the action for opening the email compose wizard without sending immediately
        return {
            'name': 'Compose Email',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(self.env.ref('mail.email_compose_message_wizard_form').id, 'form')],
            'view_id': self.env.ref('mail.email_compose_message_wizard_form').id,
            'target': 'new',
            'context': context,
        }

    # Define a separate function to update the state after email is sent
    def mark_as_sent(self):
        """ Method to mark the document as sent by changing its state """
        self.ensure_one()
        self.state = 'accept'

    def action_send_rejection_email(self):
        """Send rejection email."""
        self.ensure_one()
        template = self.env.ref('brac_procurement.notification_rejection_letter_email_template')
        if not template:
            raise UserError("Rejection email template not found!")

        # Send email
        # template.send_mail(self.id, force_send=True)
        # self.state = 'reject'

        # Compose the context for the email compose wizard
        context = dict(self.env.context or {})
        context.update({
            'default_model': 'notification.award.letter',
            'default_res_ids': self.ids,
            'default_template_id': template.id,
            'default_composition_mode': 'comment',
            'default_email_layout_xmlid': "mail.mail_notification_layout_with_responsible_signature",
        })

        # Return the action for opening the email compose wizard
        return {
            'name': 'Compose Rejection Email',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(self.env.ref('mail.email_compose_message_wizard_form').id, 'form')],
            'view_id': self.env.ref('mail.email_compose_message_wizard_form').id,
            'target': 'new',
            'context': context,
        }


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
    # lot_number = fields.Char(
    #     string='Lot Number',
    #     readonly=True,
    #     compute='_compute_lot_number',
    #     store=True
    # )

    lot_number = fields.Char(string='Lot Number')
    lot_id = fields.Many2one('request.for.quotation.line', string='LOT', domain="""[('id', 'in', rfq_line_ids)]""")
    rfq_line_ids = fields.Binary(compute='compute_rfq_lines')
    rfq_id = fields.Many2one('request.for.quotation', related='notification_aw_id.rfq_id')
    product_id = fields.Many2one('product.product', string='Product', required=True, ondelete='restrict')
    product_uom_qty = fields.Float(string='Quantity', required=True, tracking=True)
    uom_id = fields.Many2one('uom.uom', string='UOM', compute='_compute_uom_id', store=True)
    price_unit = fields.Float(string='Unit Price', compute='_compute_price_unit', required=True)
    currency_id = fields.Many2one('res.currency', string='Currency', required=True,
                                  default=lambda self: self._default_currency_id())
    subtotal = fields.Float(string='Subtotal', compute='_compute_subtotal', store=True)
    # budget_code = fields.Many2one('crossovered.budget', string='Budget Code', auto_join=True)
    other_cost_name = fields.Char(string='Other Cost Name', tracking=True)
    other_cost = fields.Float(string="Other Cost", tracking=True)
    grand_total = fields.Float(string="Grand Total(subtotal+other cost)", compute='_compute_grand_total', tracking=True)
    remarks = fields.Text(translate=True)


    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.lot_id.lot_number} - {rec.product_id.name}"

    @api.depends('rfq_id')
    def compute_rfq_lines(self):
        for rec in self:
            rec.rfq_line_ids = list(
                set(rec.rfq_id.line_ids.mapped('id')) -
                set(rec.notification_aw_id.line_ids.filtered(
                    lambda line: line.id != rec.id).mapped('lot_id.id'))
            )

    # @api.depends('order_id.rfq_id')
    # def compute_rfq_lines(self):
    #     for rec in self:
    #         rec.rfq_line_ids = list(
    #             set(rec.order_id.rfq_id.line_ids.mapped('id')) -
    #             set(rec.order_id.order_line.filtered(lambda line: line.id != rec.id).mapped('lot_id.id'))
    #         )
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

    @api.depends('subtotal', 'other_cost')
    def _compute_grand_total(self):
        for line in self:
            line.grand_total = line.subtotal + line.other_cost

    def _default_currency_id(self):
        return self.env.user.company_id.currency_id


# class MailComposeMessageCustom(models.TransientModel):
#     _inherit = 'mail.compose.message'
#
#     def send_mail(self, auto_commit=False):
#         # Call the original send_mail function to send the email
#         res = super(MailComposeMessageCustom, self).send_mail(auto_commit=auto_commit)
#
#         # Check if this email was for a notification award letter and if it was sent
#         if self.env.context.get('notification_award_letter_id'):
#             notification_id = self.env.context['notification_award_letter_id']
#             notification_record = self.env['notification.award.letter'].browse(notification_id)
#             if notification_record:
#                 notification_record.mark_as_sent()  # Update the state of the notification award letter
#
#         return res