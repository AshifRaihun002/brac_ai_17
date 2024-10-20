from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime


class AccountInvoiceCustom(models.Model):
    _inherit = 'account.move'
    _description = 'Account Move Modification For Brac'

    invoice_approval_history_ids = fields.One2many(
        comodel_name='invoice.approval.history',
        inverse_name='invoice_id',
        string="Approval History",
        copy=True, auto_join=True)

    stage_id = fields.Many2one(
        "approval.line",
        "Approval Stage",
        copy=False,
        tracking=True,
        default=lambda self: self.env["approval.line"].search(
            [('config_id.approval_type', '=', 'invoice')],
            order="sequence asc",
            limit=1,
        ),
    )
    is_user_approver = fields.Boolean(
        string='Is User Approver',
        compute='_compute_is_user_approver'
    )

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

    def approve_invoice(self):
        for record in self:
            # Validation: Check if there are any product lines in the requisition
            if not record.invoice_line_ids:
                raise ValidationError(
                    _("No products added to the  Account Invoice. Please add products to proceed."))

            # Validation: Check if the approval config exists
            approval_config = self.env["approval.config"].search([("approval_type", "=", 'invoice')], limit=1)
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
                'invoice_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }

            if next_stage and self.env.user in record.stage_id.user_ids:
                # Check if the next stage is the final stage
                final_stage = approval_config.approval_line_ids.filtered(lambda line: line.is_final())

                # If the next stage is the final stage, call `button_confirm` instead of just writing the state
                record.write({'stage_id': next_stage.id})
                record.state = 'draft'
                # if next_stage == final_stage:
                #     record.button_confirm()  # Call the parent class method for final approval
                # else:
                #     # If not final, move to the next stage
                #     record.write({'stage_id': next_stage.id, 'state': 'draft'})

                # Create the approval history record
                self.env['invoice.approval.history'].create(history_data)
            elif next_stage and self.env.user not in next_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            elif record.state == 'draft':
                # Call the parent class's button_confirm method if there's no next stage and it's in draft state
                record.action_post()

                # Create the approval history record
                self.env['invoice.approval.history'].create(history_data)
            else:
                # If no next stage, raise an error (this should technically not happen)
                raise ValidationError(_("No Approval Remaining"))

    def send_back_note(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Send Back Note'),
            'res_model': 'sent.back.wizard.invoice',  # The wizard model name remains the same
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'context': {
                # 'default_model_name': self._name,  # Pass the model name dynamically
                'invoice_id': self.id,  # Pass the current record ID dynamically
            },
        }


class PurchaseinvoiceApproval(models.Model):
    _name = 'invoice.approval.history'
    _rec_name = 'invoice_id'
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
    invoice_id = fields.Many2one(
        comodel_name='account.move',
        string="Invoice ID",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False)
    note = fields.Text('Note', translate=True)


class ApprovalLine(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('invoice', 'Invoice')], ondelete={'invoice': 'set default'})
