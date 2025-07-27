from odoo import models, fields


class PartnerZeroSalesWizard(models.TransientModel):
    _name = 'partner.zero.sales.wizard'
    _description = 'Partner Zero Sales Wizard'

    start_date = fields.Date(required=True)
    end_date = fields.Date(required=True)
    zone_ids = fields.Many2many('misl.zone', string='Zones')
    region_ids = fields.Many2many('misl.region', string='Regions')
    asc_ids = fields.Many2many('misl.area.sales.center', string='Area Sales Center(ASC)s')

    def action_show_zero_sales_partners(self):
        domain = [
            ('date_order', '>=', self.start_date),
            ('date_order', '<=', self.end_date),
            ('state', '=', 'sale'),
            ('partner_id.is_aisp', '=', True),
            ('partner_id.aisp_status', '=', 'active'),
        ]
        demographic_domain = []
        if self.zone_ids:
            demographic_domain.append(('zone_id', 'in', self.zone_ids.ids))
        if self.region_ids:
            demographic_domain.append(('region_id', 'in', self.region_ids.ids))
        if self.asc_ids:
            demographic_domain.append(('asc_id', 'in', self.asc_ids.ids))
        domain.extend(demographic_domain)
        invoices = self.env['sale.order'].search(domain)
        sold_partner_ids = invoices.mapped('partner_id').ids
        aisp_domain = [('id', 'not in', sold_partner_ids), ('is_aisp', '=', True),('aisp_status', '=', 'active')]
        aisp_domain.extend(demographic_domain)
        return {
            'type': 'ir.actions.act_window',
            'name': 'AISPS with Zero Sales',
            'res_model': 'res.partner',
            'view_mode': 'tree,form',
            'domain': aisp_domain,
            'views': [(self.env.ref('aisp_profile.view_partner_zero_sales_tree').id, 'tree'),
                     (False, 'form')],
            'target': 'current',
        }
