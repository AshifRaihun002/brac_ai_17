from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    can_semen_req = fields.Boolean(string='is Semen Req', default=False)
    can_material_saleable_req = fields.Boolean(string='is Material Saleable', default=False)
    can_material_non_saleable_req = fields.Boolean(string='is Material ASC', default=False)
    can_material_lab_saleable_req = fields.Boolean(string='is Material LAB', default=False)


