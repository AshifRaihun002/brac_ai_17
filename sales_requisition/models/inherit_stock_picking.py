from odoo import api, fields, models, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    transfer_id = fields.Many2one('transfer.distribution', string="Transfer")
    sales_requisition_id = fields.Many2one('sales.requisition', string="Requisition")
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    is_semen_distribution_to_da = fields.Boolean(string='Is Semen Distribution', default=False)
    is_semen_distribution_to_asc = fields.Boolean(string='Is Semen Distribution', default=False)
    state = fields.Selection(selection_add=[('qc_passed', 'QC Passed'), ('qc_failed', 'QC Failed'),
                                            ('src_confirm', 'Source Confirm'), ('dst_confirm', 'Destination Confirm'),
                                            ("done",)], ondelete={'qc_passed': 'cascade', 'qc_failed': 'cascade',
                                                                  'src_confirm': 'cascade', 'dst_confirm': 'cascade'})
    evaporation_loss_id = fields.Many2one('evaporation.loss', string='Evaporation Loss Ref.')

    def button_post_thaw_motility(self):
        self.ensure_one()
        existing_qc = self.check_ids.filtered(lambda check: check.qc_type == 'post_thaw_motility')
        if existing_qc:
            raise UserError(_("There is already a Motility and Intensity check existing. Please work on that!"))
        qc_type = 'post_thaw_motility'
        quality_check_obj = self.env['quality.check']
        team_id = self.env['quality.alert.team'].sudo().search([], limit=1).id
        test_type = self.env['quality.point.test_type'].sudo().search([('technical_name', '=', 'passfail')], limit=1).id

        quality_check = quality_check_obj.sudo().create({
            'qc_type': qc_type,
            'picking_id': self.id,  # Link to this picking id
            'measure_on': 'operation',  # Assuming 'operation' is the correct measure_on value
            'team_id': team_id,
            'post_thaw_initial_qty': self.move_ids_without_package.quantity,
            'test_type_id': test_type,
        })

        # Open the Quality Check form view
        return {
            'type': 'ir.actions.act_window',
            'name': _('Quality Check'),
            'view_mode': 'form',
            'res_model': 'quality.check',
            'res_id': quality_check.id,
            'target': 'current',  # Opens the form in a popup window
        }

    def confirm_source(self):
        for rec in self:
            if rec.is_semen_distribution_to_da and rec.state == 'qc_passed':
                rec.state = 'src_confirm'
            if not rec.is_semen_distribution_to_da or rec.state == 'assigned':
                rec.state = 'src_confirm'

    def confirm_destination(self):
        for rec in self:
            if rec.state == 'src_confirm':
                rec.state = 'dst_confirm'



