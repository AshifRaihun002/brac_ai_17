from odoo import api, models
from num2words import num2words


class PurchaseRequisitionReport(models.AbstractModel):
    _name = 'report.brac_procurement.report_purchase_requisition'
    _description = 'Purchase Requisition Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['brac.purchase.requisition'].browse(docids)
        subtotal = sum(line.subtotal for line in docs.line_ids)
        account_word = self.amount_to_word(subtotal)
        return {
            'doc_ids': docids,
            'doc_model': 'brac.purchase.requisition',
            'data': data,
            'docs': docs,
            'order_line_total': account_word.upper(),
            'company': self.env.user.company_id
        }

    @staticmethod
    def amount_to_word(number, currency='BDT'):
        # Convert the number to words using num2words
        amount_in_words = num2words(number, lang='en')  # Use 'en_IN' for the Indian numbering system

        # Customize the output based on your requirements
        if currency == 'BDT':
            amount_in_words += ' TAKA ONLY.'
        elif currency == 'USD':
            amount_in_words += ' DOLLARS ONLY.'
        # Add more currencies as needed
        return amount_in_words

