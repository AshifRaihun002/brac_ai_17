from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class DeliveryScheduleWizard(models.TransientModel):
    _name = 'delivery.schedule.wizard'

    requisition_id = fields.Many2one(
        comodel_name='brac.purchase.requisition',
        string="Requisition Reference",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False)


    requisition_line = fields.Many2one(comodel_name='brac.purchase.requisition.line', string=" Requisition Line Ref",
                                       required=True,
                                       ondelete='cascade',
                                       index=True,
                                       copy=False)

    product_id = fields.Many2one('product.product', string='Product', required=True, ondelete='restrict')
    assign_person = fields.Many2one('hr.employee', string='Assigned Person', required=True, ondelete='restrict')
    delivery_qty = fields.Float(string='Delivery Quantity', required=True)
    assigned_date = fields.Datetime(string='Assigned Date', required=True)
    accepted_date = fields.Datetime(string='Accepted Date', required=True)
    receive_date = fields.Datetime(string='Receive Date', required=True)
    delivery_place = fields.Many2one('stock.warehouse', string='Delivery Location', auto_join=True)
    source_location = fields.Many2one('stock.warehouse', string='Source Location', auto_join=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom_id', store=True)

    def action_create_delivery_schedule(self):
        self.ensure_one()
        # Get the context and other required data
        context = self.env.context
        # Create delivery schedule
        self.env['purchase.requisition.delivery.schedule'].create({
            'requisition_id': self.requisition_id.id,
            'product_id': self.product_id.id,
            'uom_id': self.uom_id.id,
            'assign_person': self.assign_person.id,
            'delivery_qty': self.delivery_qty,
            'assigned_date': self.assigned_date,
            'accepted_date': self.accepted_date,
            'receive_date': self.receive_date,
            'delivery_place': self.delivery_place.id,
            'source_location': self.source_location.id,
        })
