import datetime
import requests
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from markupsafe import Markup
from odoo.http import request
from urllib import parse
from odoo.osv import expression
import logging

_logger = logging.getLogger(__name__)
class InheritASC(models.Model):
    _inherit = 'misl.area.sales.center'

    aisp_ids = fields.One2many('res.partner', 'asc_id', string='Artificial Insemination Service Providers', store=True)
    number_of_AISP = fields.Integer(string='Number of Total AISP', compute='_calculated_aisp_covered')
    number_of_active_AISP = fields.Integer(string='Number of Active AISP', compute='_calculated_aisp_covered')
    number_of_union_covered = fields.Integer(string='Number of Unions Covered', compute='_calculated_aisp_covered')
    number_of_union_not_covered = fields.Integer(string='Blank Union', compute='_calculated_aisp_covered')

    @api.depends('aisp_ids','aisp_ids.union_id','aisp_ids.aisp_status')
    def _calculated_aisp_covered(self):
        for rec in self:
            rec.number_of_AISP = len(rec.aisp_ids)
            active_aisp=[aisp for aisp in rec.aisp_ids if aisp.aisp_status in ('active')]
            unions_list = rec.aisp_ids.union_id.ids
            expantion_union_list = [union_id for union_id in unions_list if
                                    union_id not in rec.union_ids.ids]
            unions = self.env['misl.union'].search([('id', 'in', expantion_union_list)])
            for union in unions:
                union.asc_id = rec.id
            union_covered = len(list(set(unions_list + expantion_union_list)))
            rec.number_of_union_covered = union_covered
            rec.number_of_union_not_covered = max((rec.number_of_union - union_covered), 0)

    def button_validate_union_thana(self):
        for rec in self:
            self_thanas = rec.thana_ids.ids
            unions = rec.union_ids
            other_thana_ids = list(set(unions.thana_id.ids) - set(self_thanas))
            other_thanas = self.env['misl.thana'].sudo().search([('id', 'in', other_thana_ids)])

            # if other_thanas:
            #     warning = {'warning': {
            #         'title': 'Multiple Thana Warning',
            #         'message': f"Union has been assigned to Thana {other_thanas}",
            #         'type': 'warning'
            #     }}
            #     return warning
            aisps_in_unions = self.env['res.partner'].sudo().search([('union_id.asc_id', '=', self.id)])
            aisp_asc_ids = aisps_in_unions.asc_id.ids
            other_asc_ids = list(set(aisp_asc_ids) - set([rec.id]))
            other_ascs = self.env['misl.area.sales.center'].sudo().search([('id', 'in', other_asc_ids)])

            if other_asc_ids or other_thanas:
                if other_ascs:
                    union_common_to_asc = list(set(other_ascs.aisp_ids.union_id.ids) & set(rec.aisp_ids.union_id.ids))
                    union_names = self.env['misl.union'].sudo().search([('id', 'in', union_common_to_asc)]).mapped(
                        'name')
                    raise UserError(
                        f"{union_names} has missing assignment of Thana {[thana.name for thana in other_thanas]} and assigned to ASC {[asc.name for asc in other_ascs]}")
                else:
                    raise UserError(
                        f"Union has missing assignment of Thana {[thana.name for thana in other_thanas]}")


class AISP(models.Model):
    _inherit = 'res.partner'

    country_id = fields.Many2one(default=lambda self: self.env['res.country'].search([('code', '=', 'BD')], limit=1))
    aisp_id = fields.Char(string='AISP ID', required=True, default='New', copy=False, tracking=True)

    @api.constrains('aisp_id')
    def unique_aisp_id(self):
        for rec in self:
            if rec.aisp_id:
                if len(self.search([('aisp_id', '=', rec.aisp_id)])) > 1:
                    raise ValidationError(_("AISP ID must be unique."))

    # company_type = fields.Selection([('individual', 'Individual'), ('company', 'Company')], string='Company Type',
    #                                 required=True, default='individual')
    asc_id = fields.Many2one('misl.area.sales.center', string='Area Sales Center(ASC)', required=False, copy=False,
                             tracking=True)
    asc_code = fields.Char(related='asc_id.code', string='Area Sales Center Code', copy=False)
    district_id = fields.Many2one('misl.district', string='District', copy=False, tracking=True)
    zone_id = fields.Many2one('misl.zone', related='asc_id.zone_id', store=True, string='Zone', copy=False)
    region_id = fields.Many2one('misl.region', related='asc_id.region_id', store=True, string='Region', copy=False)
    union_id = fields.Many2one('misl.union', string='Union', copy=False, tracking=True)
    thana_id = fields.Many2one('misl.thana', string='Upazila', copy=False, tracking=True)

    @api.constrains('union_id')
    def _validate_union_asc(self):
        for rec in self:
            if rec.union_id.asc_id and rec.union_id.asc_id != rec.asc_id:
                raise UserError(f'This Union in under {rec.union_id.asc_id.name}, Cannot assign to new ASC')
    target_value = fields.Integer(string='Target Value', copy=False)
    # eligible_for_jss = fields.Boolean(string='Eligible for Joint Saving Scheme')
    father_name = fields.Char(string=r"Father's/Husband's Name", copy=False, tracking=True)
    mother_name = fields.Char(string="Mother Name", copy=False, tracking=True)
    date_of_birth = fields.Date(string='Date of Birth', copy=False, tracking=True)
    village = fields.Char(string="Village Name", copy=False, tracking=True)
    blood_group = fields.Selection([
        ('a+', 'A+'),
        ('a-', 'A-'),
        ('b+', 'B+'),
        ('b-', 'B-'),
        ('ab+', 'AB+'),
        ('ab-', 'AB-'),
        ('o+', 'O+'),
        ('o-', 'O-'),
    ], string='Blood Group', copy=False, tracking=True)
    nid = fields.Char(string='NID/BRC', copy=False, tracking=True)
    nid_attachment = fields.Binary(string='NID/BRC Attachment', copy=False)
    education = fields.Selection([
        ('ssc', 'SSC'),
        ('dakil', 'DAKIL'),
        ('hsc', 'HSC'),
        ('diploma', 'Deploma Degree'),
        ('alim', 'ALIM'),
        ('ba', 'BA'),
        ('bsc', 'BSc Honours'),
        ('bss', 'BSS'),
        ('fazil', 'Fazil/Kamil'),
        ('bcom', 'Bcom'),
        ('ma', 'MA'),
        ('msc', 'MSc Honours'),
        ('mcom', 'Mcom'),
        ('mba', 'MBA'),
        ('dvm', 'DVM'),
        ('bsc_ah', 'Bsc in AH'),
        ('mss', 'MSS'),
    ], copy=False)

    education_certificate = fields.Binary(string='Education Certificate', copy=False)
    training_certificate = fields.Binary(string='Training Certificate', copy=False)
    govt_training_certificate = fields.Binary(string='Other Training Certificate', copy=False)
    whatsapp_number = fields.Char(string='WhatsApp Number', copy=False)
    nominee_name = fields.Char(string='1st Nominee Name', copy=False)
    nominee_nid = fields.Char(string='1st Nominee NID', copy=False)
    nominee_nid_attachment = fields.Binary(string='1st Nominee NID/BRC Attachment', copy=False)
    nominee_relation = fields.Selection(
        [('mother', 'Mother'), ('father', 'Father'), ('husband', 'Husband'), ('wife', 'Wife'), ('son', 'Son'),
         ('daughter', 'Daughter'), ('sister', 'Sister'), ('brother', 'Brother'), ('other', 'Other')],
        string='1st Nominee Relation', copy=False)
    nominee_pic = fields.Binary(string='1st Nominee Picture', copy=False)
    nominee_share = fields.Integer(string='1st Nominee Share', default=100, copy=False)

    @api.constrains('nominee_share')
    def _check_value(self):
        for rec in self:
            if rec.nominee_share > 100 or rec.nominee_share < 0:
                raise ValidationError(_('Enter Value Between 0-100.'))

    nominee1_name = fields.Char(string='2nd Nominee Name', copy=False)
    nominee1_nid = fields.Char(string='2nd Nominee NID', copy=False)
    nominee1_nid_attachment = fields.Binary(string='2nd Nominee NID/BRC Attachment', copy=False)
    nominee1_relation = fields.Selection(
        [('mother', 'Mother'), ('father', 'Father'), ('husband', 'Husband'), ('wife', 'Wife'), ('son', 'Son'),
         ('daughter', 'Daughter'), ('sister', 'Sister'), ('brother', 'Brother'), ('other', 'Other')],
        string='2nd Nominee Relation', copy=False)
    nominee1_pic = fields.Binary(string='2nd Nominee Picture', copy=False)
    nominee1_share = fields.Integer(string='2nd Nominee Share', compute='_compute_nominee_share', readonly=True,
                                    copy=False)

    @api.depends('nominee_share')
    def _compute_nominee_share(self):
        for rec in self:
            rec.nominee1_share = 100 - rec.nominee_share

    aisp_status = fields.Selection([
        ('selection', 'Selection'),
        ('training', 'Training'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('drop_out', 'Drop Out'),
        ('terminated', 'Terminated'),
        ('retired', 'Retired'),
    ], string='Status', default='selection', tracking=True, copy=False)
    aisp_dls_id = fields.Char(string='AISP DLS ID', copy=False)
    date_of_joining = fields.Date(string='Date of Joining', copy=False, tracking=True)
    date_of_closing_aie = fields.Date(string='Date of Closing with AIE', copy=False, tracking=True)
    age = fields.Integer(string='Age', compute='_compute_aisp_age', copy=False)
    date_of_discontinuation = fields.Date(string='Date of Discontinuation', copy=False, tracking=True)
    training_date_from = fields.Date(string='Training Date From', copy=False, tracking=True)
    govt_training_date_from = fields.Date(string='Other Training Date From', copy=False, tracking=True)
    training_date_to = fields.Date(string='Training Date To', copy=False, tracking=True)
    govt_training_date_to = fields.Date(string='Other Training Date To', copy=False, tracking=True)
    training_duration = fields.Char(string='Training Duration', compute='_compute_duration', copy=False, tracking=True)
    govt_training_duration = fields.Char(string='Other Training Duration', copy=False, tracking=True)
    govt_training_institution = fields.Char(string='Other Training Institution', copy=False, tracking=True)
    training_institution = fields.Selection([
        ('bau', 'Bangladesh Agricultural University (BAU)'),
        ('sau', 'Sylhet Agricultural University (SAU)'),
        ('pstu', 'Potuakhali Science & Technology University (PSTU)'),
        ('ru', 'Rajshahi University (RU)'),
        ('cvasu', 'Chattogram Veterinary & Animal Science University (CVASU)'),
        ('hstu', 'Hazi Danish Science & Technology University (HSTU)'),
        ('sba', 'Sher-E Bangla Agricultural University (SBAU)'),
        ('bmr', 'Bangobandu Seikh Mojibur Rahman Agricultural University (BMRAU)'),
        ('ccbf', 'Central Cattle Breeding Farm & AI Lab (CCBF) Savar')
    ], string='Training Institution', copy=False, tracking=True)

    internship_date_from = fields.Date(string='Internship Date From', copy=False)
    internship_date_to = fields.Date(string='Internship Date To', copy=False)
    internship_duration = fields.Char(string='Internship Duration', compute='_compute_intern_duration', copy=False)
    training_completed = fields.Boolean(string='Training Completed', copy=False)
    internship_completed = fields.Boolean(string='Internship Completed', copy=False)
    internship_certificate = fields.Binary(string='Internship Certificate', copy=False)
    application_file = fields.Binary(string='Application File', copy=False)
    is_customer = fields.Boolean(string='Is Customer', default=False, copy=False)
    is_aisp = fields.Boolean(string='Is AISP', default=False, copy=False)
    total_sales = fields.Float(string='Total Sales', copy=False)
    first_sale_date = fields.Date(string='First Sale Date', compute='_compute_sale_date', copy=False)
    last_sale_date = fields.Date(string='Last Sale Date', compute='_compute_sale_date', copy=False,default=datetime.date(2024, 12, 1), tracking=True)
    retirement_date = fields.Date(string='Retirement Date', copy=False)
    service_duration = fields.Float(string='Service Duration', compute='_compute_service_duration', store=True,
                                    copy=False)

    @api.depends('date_of_joining', 'retirement_date')
    def _compute_service_duration(self):
        for rec in self:
            if rec.date_of_joining and rec.retirement_date:
                rec.service_duration = (rec.retirement_date - rec.date_of_joining).days / 365
            else:
                if rec.date_of_joining:
                    rec.service_duration = (fields.Date.today() - rec.date_of_joining).days / 365
                else:
                    rec.service_duration = 0

    discontinuation_reason = fields.Selection(string='Discontinuation Reason', selection=[
        ('other', 'Other'),
        ('due_to_inactivity', 'Due to Inactivity'),
        ('due_to_discontinuation', 'Due to Discontinuation'),
        ('due_to_disagreement', 'Due to Disagreement'),
        ('due_to_termination', 'Due to Termination'),
    ], copy=False)
    retirement_reason = fields.Selection(string='Retirement Reason', selection=[('death', 'Due to Death'),
                                                                                ('retirement',
                                                                                 'Completion of service'),
                                                                                ('force_retirement',
                                                                                 'Early Retirement'),
                                                                                ('due_to_accident', 'Accident'), ],
                                         copy=False)
    retirement_form = fields.Binary(string='Retirement Form Attachment')
    discontinuation_note = fields.Text(string='Discontinuation Note', copy=False)

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'aisp_approval')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'aisp_approval')
        ], order='sequence', limit=1).id, help="Current approval stage.", copy=False)

    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the approval process is fully approved.", copy=False)
    approval_status = fields.Selection([
        ('draft', 'Draft'),
        ('approval_pending', 'Approval Pending'),
        ('approved', 'Approved')
    ], string='Approval Status', default='draft', tracking=True, copy=False)
    approval_history_line_ids = fields.One2many('aisp.activation.approval.history', 'aisp_id',
                                                string="Approval History", copy=False)

    is_inactive_mail_sent = fields.Boolean(string='is_inactive_mail_sent', default=False, copy=False)
    can_edit_aisp = fields.Boolean(string='Can edit aisp', default=True, compute='_has_edit_permission', copy=False)

    is_admin = fields.Boolean(string='Is admin', default=lambda self: self.env.user.has_group('base.group_erp_manager'),
                              compute='_is_admin_permission')

    def _is_admin_permission(self):
        for rec in self:
            rec.is_admin = self.env.user.has_group('base.group_erp_manager')

    @api.constrains
    def _check_joining_date(self):
        for rec in self:
            if rec.date_of_joining and rec.date_of_joining > fields.Date.today():
                raise ValidationError(_('Date of Joining cannot be greater than today\'s date.'))
            if rec.date_of_closing_aie and rec.date_of_closing_aie < rec.date_of_joining:
                raise ValidationError(_('Date of Closing with AIE cannot be less than Date of Joining.'))

    @api.constrains
    def _check_date_of_birth(self):
        for rec in self:
            if rec.date_of_birth and rec.date_of_birth > fields.Date.today():
                raise ValidationError(_('Date of Birth cannot be greater than today\'s date.'))

    def _has_edit_permission(self):
        for rec in self:
            if rec.aisp_status == 'selection' or rec.env.user.user_has_groups('aisp_profile.group_aisp_edit'):
                rec.can_edit_aisp = True
            else:
                rec.can_edit_aisp = False

    def get_record_url(self):
        base_url = request.httprequest.host_url
        record_id = self.id
        model_name = self._name
        menu_id = 352

        params = {
            'id': record_id,
            'model': model_name,
            'view_type': 'form',
            'menu_id': menu_id
        }
        query_string = parse.urlencode(params)
        record_url = f"{base_url}web?#" + query_string

        return record_url

    def action_send_email(self):
        self.ensure_one()
        if self.is_aisp:
            template = self.env.ref('aisp_profile.aisp_activating_send_mail_template')
            current_url = self.get_record_url()
            if not template:
                raise UserError("Email template not found!")

            current_stage_sequence = self.approval_stage_id.sequence

            # Find the next stage based on the current stage's sequence
            next_stage = self.env['approval.line'].sudo().search(
                [
                    ('config_id.approval_type', '=', 'aisp_approval'),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',  # Ensure it's ascending to get the immediate next stage
                limit=1
            )
            approval_user_emails = [email_list.email for email_list in next_stage.user_ids]
            template.send_mail(
                self.id,
                email_values={
                    'email_to': ','.join(approval_user_emails),
                    'email_from': self.env.user.email if self.env.user.email else self.env.company.email,
                    'subject': "AISP Account Activation",
                    'body_html': Markup(
                        f"""Dear Approval Team Member,<br/>
                        <p>
                            We are pleased to inform you that the AISP, <strong>{self.name}</strong>, associated with the ASC, <strong>{self.asc_id.name}</strong>, has been selected for training.
                        </p>
                        <p>
                            Please refer to the following link for more details about the AISP's training schedule and requirements:
                            <a href="{self.get_record_url()}" target="_blank">View AISP Profile</a>
                        </p>
                        <p>Best Regards,<br/> {self.env.company.email}</p>
                    """
                    ),
                },
                force_send=True
            )

    def send_inactivation_email(self):
        """Send inactivation notification email using the template."""
        # Get the template
        template = self.env.ref('aisp_profile.inactivate_aisp_email_template')

        # Loop over each record and send email
        for record in self:
            # Send email for each record
            email_receivers = []
            if record.asc_id.asm_id.work_email:
                email_receivers.append(record.asc_id.asm_id.work_email)
            if record.region_id.rsm_id.work_email:
                email_receivers.append(record.region_id.rsm_id.work_email)
            if email_receivers:
                template.send_mail(record.id,
                                   email_values={
                                       'email_to': ','.join(email_receivers),
                                       'email_from': self.env.user.email if self.env.user.email else self.env.company.email,
                                       'subject': "AISP Account Inactive",
                                       'body_html': Markup(
                                           f"""This is to inform you that the following Artificial Insemination Service Provider (AISP) will be
                                                inactivated within the next week.
                                                <br/><br/>
                                                <strong>AISP Name:</strong> {record.name}<br/>
                                                <strong>AISP ID:</strong> {record.aisp_id}<br/>
                                                Please take necessary steps regarding this inactivation.
                                                <br/><br/>
                                                Thank you for your attention to this matter.
                                                <br/><br/>
                                                Warm Regards,<br/>
                                                <strong>{self.company_id.name}</strong>
                                    """
                                       ),
                                   },
                                   force_send=True)

    @api.onchange('is_aisp', 'is_customer')
    def _onchange_is_customer(self):
        for rec in self:
            if rec.is_customer:
                rec.is_aisp = False
            if rec.is_aisp:
                rec.is_customer = False
    def create_user_on_web_server(self):
        """
        Calls the external API to create a user on the web server.
        """
        base_url = 'http://180.94.20.141:8000/api/auth/create-user'
        headers = {'accept': 'application/json', 'Content-Type': 'application/json'}
        for rec in self:
            data = {
                "aisp_id": rec.aisp_id,
                "mobile_number": rec.mobile,
                "full_name": rec.name,
            }
            response = requests.post(base_url, json=data, headers=headers)
            if response.status_code != 201:
                raise UserError(f"Failed to create user on web server. Error: {response.text}")
            else:
                _logger.info(f"User created successfully on web server. Response: {response.text}")

    def action_approve_stage(self):
        self.ensure_one()
        if self.is_aisp:
            if self.aisp_status != 'selection':
                raise UserError(_("Only selection stage can be approved."))
            current_stage = self.approval_stage_id
            next_stage = self.env['approval.line'].search([
                ('config_id.approval_type', '=', 'aisp_approval'),
                ('sequence', '>', current_stage.sequence)
            ], order='sequence', limit=1)
            if next_stage.is_email_send:
                self.action_send_email()
            if next_stage and self.env.user in current_stage.user_ids:
                self._log_approval_history(current_stage, next_stage)
                self.approval_stage_id = next_stage.id
                self.approval_status = 'approval_pending'
            elif next_stage and not self.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            elif not next_stage and not self.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            else:
                self._log_approval_history(current_stage, next_stage)
                self.write({
                    'is_approved': True,
                    'approval_status': 'approved',
                    'aisp_status': 'training'
                })
                self.create_user_on_web_server()

    def action_send_back(self):
        if self.is_aisp:
            return {
                'name': "Approval Send Back",
                'type': 'ir.actions.act_window',
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'loan.send.back.wizard',
                'view_id': self.env.ref('aisp_profile.send_back_wizard_form_aisp').id,
                'target': 'new',
            }

    def sent_back(self, notes=''):
        self.ensure_one()
        if self.is_aisp:
            if self.aisp_status != 'selection':
                raise UserError(_("Only selection stage can be sent back."))
            current_stage = self.approval_stage_id
            previous_stage = self.env['approval.line'].search([
                ('config_id.approval_type', '=', 'aisp_approval'),
                ('sequence', '<', current_stage.sequence)
            ], order='sequence DESC', limit=1)
            if not previous_stage:
                raise UserError(_("This is the first stage, you cannot send it back further."))
            if previous_stage and self.env.user in current_stage.user_ids:
                self._log_approval_history(current_stage, previous_stage, notes=notes)
                self.approval_stage_id = previous_stage.id
                self.is_approved = False
                self.approval_status = 'approval_pending'
            else:
                raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        if self.is_aisp:
            self.env['aisp.activation.approval.history'].sudo().create({
                'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
                'date': fields.Datetime.now(),
                'from_stage_id': from_stage.id,
                'to_stage_id': to_stage.id,
                'user_id': self.env.user.id,
                'aisp_id': self.id,
                'notes': notes
            })

    def button_change_stage(self):
        return {
            'name': "Change Stage",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'aisp.stage.change',
            'view_id': self.env.ref('aisp_profile.aisp_stage_wizard_form').id,
            'target': 'new',
            'context': {
                'default_aisp_id': self.id,
                'default_aisp_status': self.aisp_status,
            },
        }

    @api.model
    def action_inactive_aisp(self):
        partners=self.env['res.partner'].sudo().search([('is_aisp', '=', True),('aisp_status', '=', 'active')])
        for rec in partners:
            sale_order_obj = self.env['sale.order'].sudo()
            buffer_days = self.env['ir.config_parameter'].sudo().get_param(
                'aisp_profile.inactive_buffer_days')
            if not buffer_days:
                raise UserError("Inactive Buffer Days is not set.")

            last_sale_order = sale_order_obj.search(
                [('partner_id', '=', rec.id), ('state', 'in', ('sale', 'done'))],
                # Replace 'partner_id' with the appropriate field
                order='date_order desc',
                limit=1
            )
                # if not rec.is_inactive_mail_sent and last_sale_order and (
                #         fields.date.today() - last_sale_order.date_order.date()).days >= int(buffer_days) - 7:
                #     # rec.send_inactivation_email()
                #     rec.is_inactive_mail_sent = True
            if last_sale_order and (fields.date.today() - last_sale_order.date_order.date()).days >= int(
                    buffer_days):
                rec.aisp_status = 'inactive'
                rec.date_of_discontinuation = fields.Date.today()


    @api.depends('sale_order_ids', 'sale_order_ids.invoice_status', 'sale_order_ids.invoice_ids.payment_state')
    def _compute_sale_date(self):
        sale_order_obj = self.env['sale.order'].sudo()

        for record in self:
            # Get the first sale date
            if not record.is_aisp or not record.is_customer:
                record.first_sale_date = False
                record.last_sale_date = False
                if not record.date_of_joining:
                    record.date_of_joining = False
            first_sale_order = sale_order_obj.search(
                [('partner_id', '=', record.id), ('state', 'in', ['sale', 'sent'])],
                # Replace 'partner_id' with the appropriate field
                order='date_order asc',
                limit=1
            )
            record.first_sale_date = first_sale_order.date_order.date() if first_sale_order else False
            if not record.date_of_joining:
                record.date_of_joining = first_sale_order.date_order.date() if first_sale_order else False
            # Get the last sale date
            last_sale_order = sale_order_obj.search(
                [('partner_id', '=', record.id), ('state', 'in', ('sale', 'done'))],
                # Replace 'partner_id' with the appropriate field
                order='date_order desc',
                limit=1
            )
            record.last_sale_date = last_sale_order.date_order if last_sale_order else  datetime.date(2024, 12, 1)
            # record.action_inactive_aisp()

    yearly_sales = fields.Float(string='Yearly Sales')
    avg_monthly_sales = fields.Float(string='Average Monthly Sales')

    # def name_get(self):
    #     # result = super(AISP, self).name_get()
    #     result = []
    #     for rec in self:
    #         if len(super(AISP, rec).name_get()) != 0:
    #             name = super(AISP, rec).name_get()[0][1]
    #         if rec.is_aisp:
    #             name = f"{name} ({rec.aisp_id})"
    #         result.append((rec.id, name))
    #     return result
    # return [(rec.id, f"{rec.sequence}. {rec.name}") for rec in result]

    # def _compute_display_name(self):
    #     for rec in self:
    #         aisp_id = False
    #         if rec.is_aisp:
    #             aisp_id = rec.aisp_id
    #         rec.display_name = f"{rec.name} ({aisp_id})" if aisp_id else f"{rec.name}"

    # @api.model
    # def name_search(self, name='', args=None, operator='ilike', limit=100):
    #     args = args or []
    #     domain = args + ['|', ('name', operator, name), ('aisp_id', operator, name)]
    #     partners = self.search(domain, limit=limit)
    #     return partners.name_get()

    @api.model
    def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None):
        domain = domain or []
        if operator != 'ilike' or (name or '').strip():
            name_domain = ['|', ('name', 'ilike', name), ('aisp_id', operator, name)]
            domain = expression.AND([name_domain, domain])
        return self._search(domain, limit=limit, order=order)

    @api.depends('internship_date_from', 'internship_date_to')
    def _compute_intern_duration(self):
        for rec in self:
            if rec.internship_date_from and rec.internship_date_to:
                training_duration = (rec.internship_date_to - rec.internship_date_from).days % 30
                training_duration_month = (rec.internship_date_to - rec.internship_date_from).days // 30
                if training_duration_month == 1:
                    rec.internship_duration = str(training_duration_month) + ' Month' + ', ' + str(
                        training_duration) + ' Days'
                else:
                    rec.internship_duration = str(training_duration_month) + ' Months' + ', ' + str(
                        training_duration) + ' Days'
            else:
                rec.internship_duration = 'N/A'

    @api.depends('training_date_from', 'training_date_to')
    def _compute_duration(self):
        for rec in self:
            if rec.training_date_from and rec.training_date_to:
                training_duration = (rec.training_date_to - rec.training_date_from).days % 30
                training_duration_month = (rec.training_date_to - rec.training_date_from).days // 30
                if training_duration_month == 1:
                    rec.training_duration = str(training_duration_month) + ' Month' + ', ' + str(
                        training_duration) + ' Days'
                else:
                    rec.training_duration = str(training_duration_month) + ' Months' + ', ' + str(
                        training_duration) + ' Days'
            else:
                rec.training_duration = 'N/A'

    @api.depends('date_of_birth')
    def _compute_aisp_age(self):
        for rec in self:
            if rec.date_of_birth:
                today = fields.Date.today()
                age = today.year - rec.date_of_birth.year
                if today.month < rec.date_of_birth.month or (
                        today.month == rec.date_of_birth.month and today.day < rec.date_of_birth.day):
                    age -= 1
                rec.age = age
            else:
                rec.age = 0

    @api.depends('asc_id')
    def _calculate_from_asc(self):
        if self.asc_id:
            self.region_id = self.asc_id.region_id
            self.zone_id = self.asc_id.zone_id

    @api.model
    def create(self, vals):
        if vals.get('aisp_id', 'New') == 'New':
            vals['aisp_id'] = self.env['ir.sequence'].next_by_code('aisp.sequence') or 'New'
        return super(AISP, self).create(vals)

    def action_submit(self):
        self.state = 'submitted'

    def action_approve_by_rsm(self):
        self.state = 'approved_by_rsm'

    def action_approve_by_zsm(self):
        self.state = 'approved_by_zsm'

    def action_approve_by_agm(self):
        self.state = 'approved_by_agm'
        self.state = 'active'
