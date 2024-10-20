from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('semen_requisition', 'Semen Requisition'),
                                                    ('material_non_saleable',
                                                     'Material Requisition Non-Saleable'),
                                                    ('material_saleable', 'Material Requisition Saleable'),
                                                    ('damage_replacement_request', 'Damage Replacement Request'),
                                                    ('market_return', 'Market Return'),
                                                    ],
                                     ondelete={'semen_requisition': 'set default',
                                               'material_non_saleable': 'set default',
                                               'material_saleable': 'set default',
                                               'damage_replacement_request': 'set default',
                                               'market_return': 'set default',
                                               })

    material_non_salable_subtype = fields.Selection([('lab', 'LAB'), ('asc', 'ASC')],
                                                    string='Material Requisition Approval Subtype')
