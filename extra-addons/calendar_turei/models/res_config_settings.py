from odoo import fields, models

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    fallback_approver_name = fields.Char(
        string="Approver Name (Fallback)",
        config_parameter='calendar_turei.fallback_approver_name',
        default='',
    )
    fallback_approver_job = fields.Char(
        string="Approver Job (Fallback)",
        config_parameter='calendar_turei.fallback_approver_job',
        default='',
    )