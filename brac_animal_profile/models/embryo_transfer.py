from odoo import api, fields, models


class EmbryoTransferGroup(models.Model):
    _name = 'embryo.transfer.group'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Embryo Transfer Group'

    name = fields.Char(string='Group Name', required=True, tracking=True)
    bull_station_id = fields.Many2one('bull.station', string='Bull Station')
    line_ids = fields.One2many('embryo.transfer.group.line', 'group_id')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'The name must be unique!')
    ]


class EmbryoTransferGroupLine(models.Model):
    _name = 'embryo.transfer.group.line'
    _description = 'Lines of Embryo Transfer Group'

    bull_mother_id = fields.Many2one('animal.profile', string='Bull Mother',
                                     domain="[('bull_station_id', '=', parent.bull_station_id), ('animal_type', '=', 'bull_mother')]")
    breed_id = fields.Many2one('animal.breed', related='bull_mother_id.breed_id')
    heat_sync_protocol = fields.Selection([('gpg', 'GPG'), ('ppg', 'PPG')], string='Heat Sync Protocol')
    remarks = fields.Text(string='Remarks')
    group_id = fields.Many2one('embryo.transfer.group')


class EmbryoTransfer(models.Model):
    _name = 'embryo.transfer'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Embryo Transfer'

    name = fields.Char(string="Reference", readonly=True, default='New', required=True, copy=False)
    sequence = fields.Integer(string='Sequence', help="Used to order stages")
    protocol_id = fields.Many2one('heat.sync.protocol', string="Heat Sync Protocol", required=True, tracking=True)
    group_id = fields.Many2one('embryo.transfer.group', string="Group", tracking=True)
    animal_id = fields.Many2one('animal.profile', string="Animal ID", required=True, tracking=True)
    attachment = fields.Binary(string="Attachment", help="Upload a file, document, or picture")
    remarks = fields.Text(string="Remarks")
    embryo_transfer_line_ids = fields.One2many('embryo.transfer.line', 'embryo_transfer_id',
                                               string="Embryo Transfer Line")

    @api.model
    def create(self, values):
        sequence = self.env["ir.sequence"].next_by_code("embryo.transfer")
        values['name'] = sequence

        res = super(EmbryoTransfer, self).create(values)
        return res
