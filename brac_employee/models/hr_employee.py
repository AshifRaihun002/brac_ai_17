from odoo import fields, models, api


class HrEmployee(models.Model):
    _name = 'hr.employee'
    _inherit = ['hr.employee', 'model.signature']

    employee_identification = fields.Char(string='Employee ID')

    def name_get(self):
        # result = super(AISP, self).name_get()
        result = []
        for rec in self:
            if len(super(HrEmployee, rec).name_get()) != 0:
                name = super(HrEmployee, rec).name_get()[0][1]
                name = f"{name} ({rec.employee_identification})"
            result.append((rec.id, name))
        return result
        # return [(rec.id, f"{rec.sequence}. {rec.name}") for rec in result]

    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        args = args or []
        domain = args + ['|', ('name', operator, name), ('employee_identification', operator, name)]
        partners = self.search(domain, limit=limit)
        return partners.name_get()
