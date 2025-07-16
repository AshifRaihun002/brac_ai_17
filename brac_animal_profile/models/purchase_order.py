from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    is_animal_purchase = fields.Boolean(string="Is Animal Purchase?", default=False, tracking=True,
                                        help="Is this purchase order for animal purchasing?")


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    date_of_birth = fields.Date(string="Date of Birth", help="Date of Birth of the Animal")
    specification = fields.Text(string="Specification", help="Specification of the Animal")
    blood_percentage_id = fields.Many2one('blood.percentage', related='product_id.blood_percentage_id',
                                          string="Blood Percentage",
                                          help="Blood Percentage of the Animal")
    breed_id = fields.Many2one('animal.breed', related='product_id.breed_id', string="Breed",
                               help="Breed of the Animal")
    animal_id = fields.Many2one('animal.profile', string="Animal ID", help="Animal ID of the Animal")

    def _prepare_account_move_line(self, move=False):
        result = super()._prepare_account_move_line(move=move)

        result['animal_id'] = self.animal_id.id if self.animal_id else False

        return result


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    animal_id = fields.Many2one('animal.profile', string="Animal ID", help="Animal ID of the Animal")


class AccountAsset(models.Model):
    _inherit = 'account.asset'

    animal_id = fields.Many2one('animal.profile', string="Bull", help="Animal ID of the Animal")


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _auto_create_asset(self):
        assets = super(AccountMove, self)._auto_create_asset()
        for asset in assets:
            for line in asset.original_move_line_ids:
                if line.animal_id:
                    asset.write({'animal_id': line.animal_id.id})

        return assets
