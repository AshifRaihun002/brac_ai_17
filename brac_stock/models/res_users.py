from odoo import api, fields, models


class ResUser(models.Model):
    _inherit = "res.users"

    warehouse_ids = fields.Many2many(
        "stock.warehouse",
        "warehouse_users_rel",
        "user_id",
        "warehouse_id",
        string="Warehouses",
        domain="['|', '|', ('company_id', 'in', company_ids), ('company_id', '=', company_id), ('company_id', '=', False)]"
    )
    allowed_warehouse_ids = fields.Binary(
        compute="_compute_allowed_warehouse_ids",
        string="Allowed Warehouses",
        readonly=True,
    )

    @api.depends("warehouse_ids", "property_warehouse_id")
    def _compute_allowed_warehouse_ids(self):
        self.env.registry.clear_cache()
        for rec in self:
            warehouses = set(rec.warehouse_ids.ids)
            warehouses.add(rec.property_warehouse_id.id)
            rec.sudo().allowed_warehouse_ids = list(warehouses)
