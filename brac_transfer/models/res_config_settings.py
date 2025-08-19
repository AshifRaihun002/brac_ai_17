from odoo import fields, models, api, _


class ResCompany(models.Model):
    _inherit = "res.company"

    # debit_note_from_account_id = fields.Many2one(
    #     comodel_name='account.account',
    #     string="From Account",
    #     domain="[('deprecated', '=', False)]")
    #
    # debit_note_to_account_id = fields.Many2one(
    #     comodel_name='account.account',
    #     string="To Account",
    #     domain="[('deprecated', '=', False)]")
    #
    # debit_note_journal_id = fields.Many2one(
    #     comodel_name='account.journal',
    #     string="Journal")

    bull_station_adjustment_location_id = fields.Many2one(
        comodel_name='stock.location',
        string="Bull Station Adjustment Location",
        domain="[('usage', '=', 'inventory')]"
    )


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    bull_station_adjustment_location_id = fields.Many2one(
        comodel_name='stock.location',
        related="company_id.bull_station_adjustment_location_id",
        string="Bull Station Adjustment Location",
        readonly=False
    )

    # debit_note_from_account_id = fields.Many2one(
    #     comodel_name="account.account",
    #     related="company_id.debit_note_from_account_id",
    #     string="From Account",
    #     readonly=False,
    #     domain="[('deprecated', '=', False)]")
    #
    # debit_note_to_account_id = fields.Many2one(
    #     comodel_name="account.account",
    #     related="company_id.debit_note_to_account_id",
    #     string="To Account",
    #     readonly=False,
    #     domain="[('deprecated', '=', False)]")
    #
    # debit_note_journal_id = fields.Many2one(
    #     comodel_name="account.journal",
    #     related="company_id.debit_note_journal_id",
    #     string="Journal",
    #     readonly=False)
