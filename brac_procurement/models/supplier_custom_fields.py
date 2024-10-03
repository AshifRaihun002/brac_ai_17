from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime


class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_vendor = fields.Boolean(string="Is Vendor", store=True)

    supplier_type_id = fields.Many2one(
        'supplier.type',
        string='Supplier Type',
        required=False,
        help='Select or create a new Supplier Type'
    )
    supplier_type_brac_id = fields.Many2one('supplier.type.brac', string='Supplier Type Based On activity On Brac')
    trade_license_no = fields.Char (string='Trade-License No', store= True)
    tradelicense_expiration_date = fields.Date(string='Trade-License Expiration Date')
    tax_circle=fields.Many2one('tax.circle', string='Tax Circle')
    credit_rating = fields.Char(string='Credit Rating', help='Enter a numerical credit rating score')
    bin_number = fields.Char(string='Business Identification Number', store=True)
    tin_number = fields.Char(string='Tax Identification Number', store=True)
    trade_license_issue_date = fields.Date(string='Trade License Issue Date:', store=True)
    updated_vat_reg_no = fields.Char(string='Updated VAT Registration No:', store=True)
    bin_address = fields.Char(string='Bin Address:')
    vat_circle=fields.Many2one('vat.circle', string='Vat Circle', store=True)

    tax_bin_cirtificate = fields.Binary(string="Tax/Bin Certificate", help="Tax/Bin Certificate", store=True)
    tax_return_cirtificate = fields.Binary(string="Tax Return Certificate", help="Tax Return Certificate", store=True)
    other_doc = fields.Binary (string="Other Documents:", store=True, help="Necessary Documents")

    supplier_business_type = fields.Char (string='Supplier Business Type')
    item_category = fields.Char (string='Item Category')

    bank_name = fields.Char (string='Bank Name')
    brunch_name = fields.Char (string='Branch Name')
    account_name = fields.Char (string='Account Name')
    account_no = fields.Char (string='A/C No')
    acount_type = fields.Char (string='A/C Type')
    default = fields.Char(string='Default')



class SupplierType(models.Model):
    _name = 'supplier.type'
    _description = 'Supplier Type'

    name = fields.Char(string='Supplier Type', required=True, unique=True)


class SupplierTypeBrac(models.Model):
    _name = 'supplier.type.brac'
    _description = 'Supplier Type'

    name = fields.Char(string='Supplier Type Based On BRAC Activity', required=True, unique=True)


class TaxCircle(models.Model):
    _name = 'tax.circle'
    _description = 'Tax Circle'

    name = fields.Char(string='Tax Circle Name', required=True)
    code = fields.Char(string='Tax Circle Code', required=True, unique=True)

class VatCircle(models.Model):
    _name = 'vat.circle'
    _description = 'VAT Circle'

    name = fields.Char(string='Vat Circle Name', required=True)
    code = fields.Char(string='Vat Circle Code', required=True, unique=True)