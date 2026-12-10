from odoo import api, fields, models

class OrganizationalGroup(models.Model):
    _name = 'calendar_turei.organizational_group'
    _description = 'Organizational Group'

    name = fields.Char(string='Name *', required=True)
    group_member_ids = fields.One2many(
        comodel_name='calendar_turei.group_member', 
        inverse_name='organizational_group_id', 
        string='Members *', 
        required=True, 
    )