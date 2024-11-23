from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class NameApproval(models.Model):
    _name = 'name.approval'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Name Approval'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    bull_station_id = fields.Many2one('bull.station', string="Bull Station", required=True, tracking=True)
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True, tracking=True)
    date = fields.Date(string="Approval Date", required=True, tracking=True)
    line_ids = fields.One2many('name.approval.line', 'approval_id', string="Name Lines")
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'name_approval')]",
                                        readonly=True, help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].search(
                                            [('config_id.approval_type', '=', 'name_approval')],
                                            order="sequence asc", limit=1))
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False)
    approval_history_line_ids = fields.One2many('animal.approval.history', 'name_approval_id', string="Approval History")

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['animal.approval.history'].create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'name_approval_id': self.id,
            'notes': notes
        })

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('name.approval') or 'New'
        return super(NameApproval, self).create(vals)

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'name_approval'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)

        if next_stage and self.env.user in current_stage.user_ids:
            self.approval_stage_id = next_stage.id
            self._log_approval_history(current_stage, next_stage)
        elif next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        elif not next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self.is_approved = True
            self._apply_selected_name()

    def _apply_selected_name(self):
        selected_line = self.line_ids.filtered(lambda l: l.select)
        if len(selected_line) > 1:
            raise UserError(_("Please select only one name for approval!"))
        elif len(selected_line) == 0:
            raise UserError(_("Please select a name for approval!"))
        else:
            self.animal_id.animal_name = selected_line.name

    def button_sent_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.sent.back.wizard',
            'view_id': self.env.ref('brac_animal_profile.sent_back_wizard_form').id,
            'target': 'new',
        }

    def action_sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id

        # Find the previous stage
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'name_approval'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further!"))

        # Check if the user is allowed to send back to the previous stage
        if previous_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage!"))


class NameApprovalLine(models.Model):
    _name = 'name.approval.line'
    _description = 'Name Approval Line'

    name = fields.Char(string="Proposed Name", required=True, help="Name to be proposed for approval")
    select = fields.Boolean(string="Select", help="Select this name for approval")
    approval_id = fields.Many2one('name.approval', string="Approval Reference")

    @api.constrains('name', 'approval_id')
    def _check_unique_name(self):
        for record in self:
            if self.search_count([('name', '=', record.name), ('approval_id', '=', record.approval_id.id)]) > 1:
                raise ValidationError(
                    _("The proposed name '%s' already exists for this approval!") % record.name)


