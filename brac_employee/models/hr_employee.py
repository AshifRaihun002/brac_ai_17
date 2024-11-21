from odoo import fields, models, api
from odoo.osv import expression


class HrEmployee(models.Model):
    _name = 'hr.employee'
    _inherit = ['hr.employee', 'model.signature']
    _rec_names_search = ['name', 'employee_identification']

    employee_identification = fields.Char(string='Employee ID')

    # def name_get(self):
    #     # result = super(AISP, self).name_get()
    #     result = []
    #     for rec in self:
    #         if len(super(HrEmployee, rec).name_get()) != 0:
    #             name = super(HrEmployee, rec).name_get()[0][1]
    #             name = f"{name} ({rec.employee_identification})"
    #         result.append((rec.id, name))
    #     return result
        # return [(rec.id, f"{rec.sequence}. {rec.name}") for rec in result]

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.name} ({rec.employee_identification})" if rec.employee_identification else f"{rec.name}"

    # @api.model
    # def name_search(self, name='', args=None, operator='ilike', limit=100):
    #     args = args or []
    #     domain = args + ['|', ('name', operator, name), ('employee_identification', operator, name)]
    #     partners = self.search(domain, limit=limit)
    #     return partners.name_get()

    # @api.model
    # def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None):
    #     domain = domain or []
    #     if operator != 'ilike' or (name or '').strip():
    #         name_domain = ['|', ('name', 'ilike', name), ('employee_identification', operator, name)]
    #         domain = expression.AND([name_domain, domain])
    #     return self._search(domain, limit=limit, order=order)


class HrEmployeePublic(models.Model):
    _inherit = 'hr.employee.public'

    employee_identification = fields.Char(string='Employee ID')
