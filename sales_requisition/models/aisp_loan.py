from odoo import models, fields, api
from datetime import timedelta


class AispLoanInstallment(models.Model):
    _name = 'aisp.loan.installment'
    _description = 'AISP Loan Installment'

    loan_id = fields.Many2one('aisp.loan', string='Loan Reference', required=True, ondelete='cascade')
    installment_no = fields.Char(string='Installment No.', required=True, readonly=True, default='New')
    name = fields.Char(string='Name', required=True, readonly=True, default='New')
    installment_date = fields.Date(string='Installment Date', required=True)
    due_date = fields.Date(string='Due Date', required=True)
    amount = fields.Float(string='Amount', required=True)
    status = fields.Selection([
        ('pending', 'Pending'),
        ('paid', 'Paid')
    ], string='Status', default='pending')

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['installment_no'] = self.env['ir.sequence'].next_by_code('aisp.loan.installment.id') or 'New'
            vals['name'] = self.env['ir.sequence'].next_by_code('aisp.loan.installment.name') or 'New'
        return super(AispLoanInstallment, self).create(vals)

class AispLoan(models.Model):
    _name = 'aisp.loan'
    _description = 'AISP Loan'

    name = fields.Char(string='Loan Reference', required=True, readonly=True, default='New')
    aisp_id = fields.Many2one('res.partner', string="AISP", required=True, ondelete='cascade')
    aisp_name = fields.Char(string='AISP Name', related='aisp_id.name')
    asc_id = fields.Many2one('misl.area.sales.center', string="Area Sales Center", related='aisp_id.asc_id',
                             readonly=True)
    zone_id = fields.Many2one('misl.zone', string="Zone", related='aisp_id.asc_id.zone_id', readonly=True)
    region_id = fields.Many2one('misl.region', string="Region", related='aisp_id.asc_id.region_id', readonly=True)
    id_no = fields.Char(string='ID No.')
    father_name = fields.Char(string="Father's/Husband's Name")
    mother_name = fields.Char(string="Mother's Name")
    mobile = fields.Char(string='Mobile')
    nid_no = fields.Char(string='NID No.')
    installment_start_date = fields.Date(string='Installment Start Date')
    aisp_emp_type = fields.Selection([('new', 'New'), ('old', 'Old')], string='AISP Emp Type')
    total_price_package = fields.Float(string='Total Price of Package')
    loan_amount = fields.Float(string='Loan Amount')
    advance_deposit = fields.Float(string='Advance Deposit')
    purpose_of_loan = fields.Text(string='Purpose of Loan')
    number_of_installments = fields.Integer(string='Number of Installments')
    due_day = fields.Integer(string='Due Day')

    # One2many field for the installment lines
    installment_ids = fields.One2many('aisp.loan.installment', 'loan_id', string='Installments')

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('aisp.loan.name') or 'New'
        return super(AispLoan, self).create(vals)

    def generate_installments(self):
        for record in self:
            installment_amount = record.loan_amount / record.number_of_installments
            installment_date = record.installment_start_date
            for i in range(record.number_of_installments):
                due_date = installment_date + timedelta(days=record.due_day * i)
                self.env['aisp.loan.installment'].create({
                    'loan_id': record.id,
                    'installment_no': f'{record.name}/INS-{i + 1:03d}',
                    'installment_date': installment_date,
                    'due_date': due_date,
                    'amount': installment_amount,
                })
                installment_date = due_date
