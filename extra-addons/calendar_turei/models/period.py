from odoo import api, fields, models

class Period(models.Model):
    _name = 'calendar_turei.period'
    _description = 'Period'

    name = fields.Char(string='Name *', required=True)
    start_date = fields.Date(string='Start Date *', required=True)
    end_date = fields.Date(string='End Date *', required=True)
    anual = fields.Boolean(string='Represents a Year')