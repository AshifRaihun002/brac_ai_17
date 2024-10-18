from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class SentBackWizardRfq(models.TransientModel):
    _name = 'sent.back.wizard.rfq'


    note = fields.Text(string='Note')

    def send_back_rfq(self):
        rfq_id = self.env.context.get('active_id')
        rfq = self.env['request.for.quotation'].browse(rfq_id)
        if not rfq_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = rfq.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', rfq.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order = 'sequence desc', limit=1
        )

        if previous_stage and self.env.user in previous_stage.user_ids:
            # Update the stage_id of the requisition to the previous stage

            # Log the send back action in approval history
            self.env['rfq.approval.history'].create({
                'action_type': 'sent_back',
                'rfq_id': rfq_id,
                'stage_id': rfq.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            rfq.write({'stage_id': previous_stage.id})
        elif previous_stage and self.env.user not in previous_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            raise ValidationError(_("No previous stage found to send back."))

        note = fields.Text(string='Note')
        model_name = fields.Char(string='Model Name')  # New field to store the model name

    # def send_back(self, model_name, history_model_name, approval_line_model_name='approval.line',
    #               stage_field='stage_id', config_field='config_id', sequence_field='sequence'):
    #     """
    #     Generalized method to send back any record based on the stage in an approval process.
    #
    #     Args:
    #         model_name (str): Name of the model to operate on (e.g., 'request.for.quotation').
    #         history_model_name (str): Name of the history model to log actions (e.g., 'rfq.approval.history').
    #         approval_line_model_name (str): Name of the model that handles stages (default is 'approval.line').
    #         stage_field (str): The field name that represents the stage in the model (default is 'stage_id').
    #         config_field (str): The field name that represents the config for the approval line (default is 'config_id').
    #         sequence_field (str): The field name that represents the sequence of stages (default is 'sequence').
    #     """
    #     record_id = self.env.context.get('active_id')
    #     record = self.env[model_name].browse(record_id)
    #
    #     if not record_id:
    #         raise ValidationError(_("No record associated with this action."))
    #
    #     current_stage = getattr(record, stage_field)
    #     current_stage_sequence = getattr(current_stage, sequence_field)
    #
    #     # Find the previous stage in the same approval config
    #     previous_stage = self.env[approval_line_model_name].sudo().search(
    #         [
    #             (config_field, '=', getattr(current_stage, config_field).id),
    #             (sequence_field, '<', current_stage_sequence),
    #         ], order=f'{sequence_field} desc', limit=1
    #     )
    #
    #     if previous_stage:
    #         # Update the stage of the record to the previous stage
    #
    #         # Log the send-back action in the history model
    #         self.env[history_model_name].create({
    #             'action_type': 'sent_back',
    #             f'{model_name}_id': record_id,  # Dynamically store the model's ID
    #             stage_field: current_stage.id,
    #             'user_id': self.env.user.id,
    #             'date': fields.Datetime.now(),
    #             'note': self.note,
    #         })
    #
    #         # Update the record's stage
    #         record.write({stage_field: previous_stage.id})
    #     else:
    #         raise ValidationError(_("No previous stage found to send back."))
    #
    # def send_back_rfq(self):
    #     self.send_back(
    #         model_name='request.for.quotation',
    #         history_model_name='rfq.approval.history'
    #     )
    #
    # def send_back_fp(self):
    #     self.send_back(
    #         model_name='framework.agreement',
    #         history_model_name='fp.approval.history',
    #         # history_field_name='fp_id',
    #     )


class SentBackWizardRfq(models.TransientModel):
    _name = 'sent.back.wizard.fp'


    note = fields.Text(string='Note')

    def send_back_fp(self):
        fp_id = self.env.context.get('active_id')
        fp = self.env['framework.agreement'].browse(fp_id)
        if not fp_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = fp.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', fp.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order = 'sequence desc', limit=1
        )

        if previous_stage and self.env.user in previous_stage.user_ids:
            # Update the stage_id of the requisition to the previous stage

            # Log the send back action in approval history
            self.env['fp.approval.history'].create({
                'action_type': 'sent_back',
                'fp_id': fp_id,
                'stage_id': fp.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            fp.write({'stage_id': previous_stage.id})
        elif previous_stage and self.env.user not in previous_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            raise ValidationError(_("No previous stage found to send back."))


class SentBackWizardSingleSource(models.TransientModel):
    _name = 'sent.back.wizard.ss'


    note = fields.Text(string='Note')

    def send_back_ss(self):
        ss_id = self.env.context.get('active_id')
        ss_dp = self.env['single.source.req'].browse(ss_id)
        if not ss_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = ss_dp.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', ss_dp.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order = 'sequence desc', limit=1
        )

        if previous_stage and self.env.user in previous_stage.user_ids:
            # Update the stage_id of the requisition to the previous stage

            # Log the send back action in approval history
            self.env['single.source.approval.history'].create({
                'action_type': 'sent_back',
                'ss_id': ss_id,
                'stage_id': ss_dp.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            ss_dp.write({'stage_id': previous_stage.id})
        elif previous_stage and self.env.user not in previous_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            raise ValidationError(_("No previous stage found to send back."))


class SentBackWizardPurchase(models.TransientModel):
    _name = 'sent.back.wizard.po'


    note = fields.Text(string='Note')

    def send_back_po(self):
        po_id = self.env.context.get('active_id')
        po = self.env['purchase.order'].browse(po_id)
        if not po_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = po.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', po.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order = 'sequence desc', limit=1
        )

        if previous_stage and self.env.user in previous_stage.user_ids:
            # Update the stage_id of the requisition to the previous stage

            # Log the send back action in approval history
            self.env['po.approval.history'].create({
                'action_type': 'sent_back',
                'po_id': po_id,
                'stage_id': po.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            po.write({'stage_id': previous_stage.id})
        elif previous_stage and self.env.user not in previous_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            raise ValidationError(_("No previous stage found to send back."))


class SentBackWizardInvoice(models.TransientModel):
    _name = 'sent.back.wizard.invoice'

    note = fields.Text(string='Note')

    def send_back_invoice(self):
        invoice_id = self.env.context.get('active_id')
        invoice = self.env['account.move'].browse(invoice_id)
        if not invoice_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = invoice.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', invoice.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order = 'sequence desc', limit=1
        )

        if previous_stage and self.env.user in previous_stage.user_ids:
            # Update the stage_id of the requisition to the previous stage

            # Log the send back action in approval history
            self.env['po.approval.history'].create({
                'action_type': 'sent_back',
                'po_id': invoice_id,
                'stage_id': invoice.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            invoice.write({'stage_id': previous_stage.id})
        elif previous_stage and self.env.user not in previous_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            raise ValidationError(_("No previous stage found to send back."))


class SentBackWizardProcurementPlan(models.TransientModel):
    _name = 'sent.back.wizard.pplan'


    note = fields.Text(string='Note')

    def send_back_plan(self):
        pp_id = self.env.context.get('active_id')
        pplan = self.env['procurement.plan'].browse(pp_id)
        if not pp_id:
            raise ValidationError(_("No requisition associated with this record."))

        current_stage_sequence = pplan.stage_id.sequence

        # Find the previous stage in the same approval config
        previous_stage = self.env['approval.line'].sudo().search(
            [
                ('config_id', '=', pplan.stage_id.config_id.id),
                ('sequence', '<', current_stage_sequence),
            ], order = 'sequence desc', limit=1
        )

        if previous_stage:
            # Update the stage_id of the requisition to the previous stage

            # Log the send back action in approval history
            self.env['proplan.approval.history'].create({
                'action_type': 'sent_back',
                'plan_id': pp_id,
                'stage_id': pplan.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': self.note,
            })
            pplan.write({'stage_id': previous_stage.id})
        else:
            raise ValidationError(_("No previous stage found to send back."))

