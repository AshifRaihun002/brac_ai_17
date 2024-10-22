from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    is_driver_cost = fields.Boolean(string="Is Driver's Cost?", default=False, tracking=True,
                                    help="Is this product an driver's cost?")

    is_vehicle_cost = fields.Boolean(string="Is Vehicle's Cost?", default=False, tracking=True,
                                     help="Is this product an Vehicle's cost?")

    is_fuel_consumption = fields.Boolean(string="Is Fuel Consumption?", default=False, tracking=True,
                                         help="Is this product an fuel consumption?")

    is_fuel_cost = fields.Boolean(string="Is Fuel Cost?", default=False, tracking=True,
                                  help="Is this product an fuel cost?")

    is_mobil_cost = fields.Boolean(string="Is Mobil Change Cost?", default=False, tracking=True,
                                   help="Is this product an mobil change cost?")

    is_filter_cost = fields.Boolean(string="Is Filter Cost?", default=False, tracking=True,
                                    help="Is this product an filter cost?")

    is_toll_cost = fields.Boolean(string="Is Toll Cost?", default=False, tracking=True,
                                  help="Is this product an toll cost?")

    is_other_vehicle_cost = fields.Boolean(string="Is Other Vehicle Cost?", default=False, tracking=True,
                                           help="Is this product an other vehicle cost?")

    is_driver_ta_da = fields.Boolean(string="Is Driver's TA/DA Cost?", default=False, tracking=True,
                                     help="Is this product an driver's TA/DA cost?")

    is_driver_overtime_cost = fields.Boolean(string="Is Driver's Overtime Allowance?", default=False, tracking=True,
                                             help="Is this product an driver's overtime allowance?")

    is_driver_salary = fields.Boolean(string="Is Driver's Salary?", default=False, tracking=True,
                                      help="Is this product an driver's Salary?")

    @api.onchange('is_driver_cost', 'is_vehicle_cost')
    def _onchange_is_driver_cost(self):
        for rec in self:
            if rec.is_driver_cost or rec.is_vehicle_cost:
                rec.detailed_type = 'service'
            else:
                rec.detailed_type = 'product'
