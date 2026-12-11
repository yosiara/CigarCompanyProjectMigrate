# -*- coding: utf-8 -*-
from odoo import api, fields, models, tools


class MachineType(models.Model):
    _name = 'process_control.machine_type'
    _description = 'Machine Type'
    
    name = fields.Char('Name *', size=40, required=True)

    _name_uniq = models.Constraint(
        'UNIQUE(name)',
        'This type of machine already exists!'
    )
