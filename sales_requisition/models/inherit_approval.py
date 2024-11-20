from odoo import api, fields, models


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('semen_requisition', 'Semen Requisition'),
                                                    ('material_non_saleable',
                                                     'Material Requisition Non-Saleable'),
                                                    ('material_saleable', 'Material Requisition Saleable'),
                                                    ('damage_replacement_supply_chain',
                                                     'Damage Replacement Request Supply Chain'),
                                                    ('damage_replacement_delivery_agent',
                                                     'Damage Replacement Request Delivery Agent'),
                                                    ('damage_replacement_asc',
                                                     'Damage Replacement Request Area Sales Center(ASC)'),
                                                    ('damage_replacement_aisp', 'Damage Replacement Request AISP'),
                                                    ('market_return', 'Market Return'),
                                                    ],
                                     ondelete={'semen_requisition': 'set default',
                                               'material_non_saleable': 'set default',
                                               'material_saleable': 'set default',
                                               'damage_replacement_supply_chain': 'set default',
                                               'damage_replacement_delivery_agent': 'set default',
                                               'damage_replacement_asc': 'set default',
                                               'damage_replacement_aisp': 'set default',
                                               'market_return': 'set default',
                                               })

    material_non_salable_subtype = fields.Selection([('asc', 'ASC'), ('lab', 'LAB')],
                                                    string='Material Requisition Approval Subtype')
