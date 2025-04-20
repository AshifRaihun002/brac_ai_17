from odoo import fields, models, api, _
import calendar

from odoo.exceptions import UserError


class RevisionLine(models.Model):
    _name = 'sales.target.revision.line'
    _description = 'Revision Line'
    _sql_constraints = [
        ('unique_product_per_revision', 'UNIQUE (product_revision_line_id,product_id, month)',
         'A product can only have one target per month in a specific sales target revision.')
    ]
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    product_target_line_id = fields.Many2one('brac.product.sales.target.line', string='Sales Target Line',
                                             ondelete='cascade', store=True)
    product_revision_line_id = fields.Many2one('sales.target.revision', string="Revision", required=True)
    month = fields.Selection(
        selection=lambda self: self._get_month_selection(),
        string='Month',
        related='product_revision_line_id.month',
        help="Select a month for which the target is set.",
        readonly=True,
        store=True,
    )

    previous_target_value = fields.Float(string="Previous Target (Dozes)",
                                         related='product_target_line_id.target_value', store=True)
    new_target_value = fields.Float(string="New Target (Dozes)", store=True)
    product_id = fields.Many2one('product.template', string='Product', required=True, ondelete='cascade')

    @api.onchange('month', 'product_id')
    def _onchange_month_product_id(self):
        self.ensure_one()
        if self.month and self.product_id:
            self.product_target_line_id = self.env['brac.product.sales.target.line'].search(
                [('month', '=', self.month), ('product_id', '=', self.product_id.id),
                 ('sales_target_id', '=', self.product_revision_line_id.target_id.id)], limit=1
            )

    def _get_month_selection(self):
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]


class TargetRevision(models.Model):
    _name = 'sales.target.revision'
    _description = 'Revise Sales Target'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    asc_id = fields.Many2one('misl.area.sales.center', string="ASC", required=True)
    fiscal_year = fields.Many2one('account.fiscal.year', string='Fiscal Year', required=True)
    target_id = fields.Many2one('brac.sales.target', string="Sales Target", store=True)
    month = fields.Selection(
        selection=lambda self: self._get_month_selection(),
        string='Month',
        default=lambda self: self._get_month_selection()[0][0],
        help="Select a month for which the target is set.",
        required=True,
        store=True,
    )

    def _get_month_selection(self):
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]

    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved')],
                             string='State', readonly=True, default='draft', tracking=True)
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'target_revise')]",
                                        readonly=True, default=lambda self: self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'target_revise')
        ], order='sequence', limit=1).id,
                                        help="Current approval stage.")
    is_approved = fields.Boolean(string="Is Approved", readonly=True, default=False,
                                 help="Indicates if the Target revise is fully approved.")
    revision_line_ids = fields.One2many('sales.target.revision.line', 'product_revision_line_id',
                                        string="Revision Lines")

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'target_revise'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)
        if next_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        elif not next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self._log_approval_history(current_stage, next_stage)
            self._action_approve()
            self.write({
                'is_approved': True,
                'state': 'approved'
            })
        # if next_stage.is_final():
        #     self.approval_stage_id = next_stage.id
        #     self.is_approved = True
        #     self.state = 'approved'
        # elif next_stage and self.env.user in next_stage.user_ids:
        #     self._log_approval_history(current_stage, next_stage)
        #     self.approval_stage_id = next_stage.id
        #     self.state = 'approval_pending'
        # elif next_stage and not self.env.user in next_stage.user_ids:
        #     raise UserError("You are not allowed to approve this stage.")

    def action_send_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.send.back.wizard',
            'view_id': self.env.ref('sales_target.send_back_wizard_form').id,
            'target': 'new',
        }

    def sent_back(self, notes=''):
        self.ensure_one()
        # self._register_send_back()
        current_stage = self.approval_stage_id

        # Find the previous stage
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'target_revise'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))

        # Check if the user is allowed to send back to the previous stage
        if previous_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'approval_pending'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['target.approval.history.revise'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'revise_id': self.id,
            'notes': notes
        })

    @api.onchange('asc_id', 'fiscal_year', 'month')
    def _onchange_asc_fiscal_year(self):
        """
        Populate revision_line_ids with lines from product_sales_target_line_ids
        that match the selected month.
        """
        for record in self:
            if record.asc_id and record.fiscal_year and record.month:
                target = record.env['brac.sales.target'].search(
                    [('asc_id', '=', record.asc_id.id), ('fiscal_year', '=', record.fiscal_year.id)], limit=1)
                record.target_id = target

                # Clear existing lines
                record.revision_line_ids = [(6, 0, [])]

                if target:
                    revision_lines = []
                    for line in target.product_sales_target_line_ids.filtered(lambda l: l.month == record.month):
                        revision_lines.append((0, 0, {
                            'product_id': line.product_id.id,
                            'month': line.month,
                            'product_target_line_id': line.id,
                            'previous_target_value': line.target_value,
                            'new_target_value': line.target_value,
                        }))
                    record.revision_line_ids = revision_lines


    def _action_approve(self):
        self.ensure_one()
        for line in self.revision_line_ids:
            if line.product_target_line_id:
                line.product_target_line_id.target_value = line.new_target_value
            else:
                line.product_target_line_id = self.env['brac.product.sales.target.line'].create({
                    'target_value': line.new_target_value,
                    'month': line.month,
                    'product_id': line.product_id.id,
                    'sales_target_id': self.target_id.id
                })

    def _get_month_selection(self):
        return [(str(i), calendar.month_name[i]) for i in range(1, 13)]
