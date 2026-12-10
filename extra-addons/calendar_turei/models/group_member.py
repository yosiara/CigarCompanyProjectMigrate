from odoo import api, fields, models

class GroupMember(models.Model):
    _name = 'calendar_turei.group_member'
    _description = 'Group Member'

    name = fields.Char(string='Name', related='employee_id.name', store=True)
    employee_id = fields.Many2one(
        comodel_name='hr.employee', 
        string='Employee *', 
        required=True, 
    )
    job_id = fields.Many2one(
        comodel_name='hr.job', 
        string='Job Position', 
        related='employee_id.job_id', 
        store=True, 
    )
    membership_type_id = fields.Many2one(
        comodel_name='calendar_turei.membership_type', 
        string='Membership Type *', 
        required=True, 
    )
    organizational_group_id = fields.Many2one(
        comodel_name='calendar_turei.organizational_group',
        string='Organizational Group',
    )