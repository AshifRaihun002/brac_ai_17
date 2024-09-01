from odoo import api, fields, models, _


class FeedDelivery(models.Model):
    _name = 'feed.delivery'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = "Feed Delivery"

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    from_date = fields.Date(string="From Date", required=True, help="From Date of the Feed Delivery", tracking=True)
    to_date = fields.Date(string="To Date", required=True, help="To Date of the Feed Delivery", tracking=True)
    days = fields.Float(string="Days", compute="_compute_days", help="Days between From Date and To Date")
    shed_ids = fields.Many2many('animal.shed', string="Shed", help="Shed of the Animal", tracking=True)
    stage = fields.Selection([('quarantine', 'Quarantine'),
                              ('rearing', 'Rearing'),
                              ('trial', 'Trial'),
                              ('production', 'Production'),
                              ('isolation', 'Isolation'),
                              ('culling', 'Culling'),
                              ('dry', 'Dry'),
                              ('lactating', 'Lactating')], string="Stage", tracking=True)
    feed_delivery_line_ids = fields.One2many('feed.delivery.line', 'feed_delivery_id', string="Feed Delivery Line")

    @api.model
    def create(self, values):
        values['name'] = self.env['ir.sequence'].next_by_code('feed.delivery') or _('New')
        return super(FeedDelivery, self).create(values)

    @api.depends('from_date', 'to_date')
    def _compute_days(self):
        for record in self:
            if record.from_date and record.to_date:
                record.days = (record.to_date - record.from_date).days
            else:
                record.days = 0


    def button_delivery_feed(self):
        pass


class FeedDeliveryLine(models.Model):
    _name = 'feed.delivery.line'
    _description = "Feed Delivery Line"

    feed_delivery_id = fields.Many2one('feed.delivery', string="Feed Delivery")
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True, help="Animal ID of the Animal")
    animal_name = fields.Char(related="animal_id.animal_name", string="Name", help="Name of the Animal")
    blood_percentage_id = fields.Many2one('blood.percentage', related='animal_id.blood_percentage_id',
                                          string="Blood Percentage")
    breed_id = fields.Many2one('animal.breed', related="animal_id.breed_id", string="Breed", help="Breed of the Animal")
    stage = fields.Selection(related="animal_id.state", string="Stage", help="Stage of the Animal")
    product_id = fields.Many2one('product.product', string="Product", required=True, help="Feed you want to Delivery")
    quantity = fields.Integer(string="Quantity", required=True, help="Quantity of the Feed")
    uom_id = fields.Many2one('uom.uom', string="UoM", required=True, help="UoM of the Feed")
