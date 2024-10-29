from odoo import models, fields

class ProductPromotion(models.Model):
    _name = 'product.promotion'
    _description = 'Product Promotion'
    _rec_name = 'name'

    name= fields.Char(string='Name')
    main_product_id = fields.Many2one('product.product', string="Main Product", required=True)
    promotion_products = fields.One2many('promotion.line', 'promotion_id', string="Free Products")
    required_quantity = fields.Float(string="Minimum Quantity", default=1.0, help="Minimum quantity of main product to trigger the promotion.")

class PromotionLine(models.Model):
    _name = 'promotion.line'
    _description = 'Promotion Line'

    promotion_id = fields.Many2one('product.promotion', string="Promotion")
    product_id = fields.Many2one('product.product', string="Free Product", required=True)
    free_quantity = fields.Float(string="Free Quantity", required=True,default=1.0)