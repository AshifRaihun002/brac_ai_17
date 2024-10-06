from odoo import api, models
from num2words import num2words
from datetime import datetime
import pytz
from num2words import num2words


class JournalVoucherEntryReport(models.AbstractModel):
    _name = 'report.brac_procurement.report_journal_voucher_entry'
    _description = 'Journal Voucher Entry Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        # Fetch the voucher records
        docs = self.env['voucher.entry'].browse(docids)

        # Calculate total debit and total credit
        total_debit = sum(line.debit for line in docs.jv_line_ids)
        total_credit = sum(line.credit for line in docs.jv_line_ids)

        # Convert the total amount (total debit in this case) into words
        amount_in_words = self.amount_to_text(total_debit, lang='en', currency=docs[0].company_id.currency_id.name)

        return {
            'doc_ids': docids,
            'doc_model': 'voucher.entry',
            'data': data,
            'docs': docs,
            'toal_value':'test',
            'total_debit': total_debit,
            'total_credit': total_credit,
            'amount_in_words': amount_in_words,
            'company': self.env.user.company_id,
        }

    @staticmethod
    def amount_to_word(number, currency='BDT'):
        amount_in_words = num2words(number, lang='en')  # Convert number to words
        if currency == 'BDT':
            amount_in_words += ' TAKA ONLY.'
        elif currency == 'USD':
            amount_in_words += ' DOLLARS ONLY.'
        return amount_in_words


    def get_user_local_time(self):
        user_tz = self.env.user.tz or 'UTC'
        utc_time = datetime.now(pytz.utc)
        user_time = utc_time.astimezone(pytz.timezone(user_tz))
        return user_time