from odoo import api, models, fields, _
import logging

_logger = logging.getLogger(__name__)

class ResUsersExtended(models.Model):
    _inherit = 'res.users'

    can_edit = fields.Boolean(
        compute='_compute_can_edit',
        string='Can Edit',
    )
                
    name         = fields.Char(user_writeable=False)
    email        = fields.Char(user_writeable=False)
    phone        = fields.Char(user_writeable=False)
    image_1920 = fields.Binary(user_writeable=False)
    work_email   = fields.Char(user_writeable=False)
    work_phone   = fields.Char(user_writeable=False)
    mobile_phone = fields.Char(user_writeable=False)

    def _compute_can_edit(self):
        permitted = self.env.user.has_group('base.group_erp_manager')
        for rec in self:
            rec.can_edit = permitted

    @api.model
    def get_username(self, login: str = False):
        if login:
            username = login.split('@')[0] if '@' in login else login
        else:
            self.ensure_one()
            username = self.login.split('@')[0] if '@' in self.login else self.login
        return username

    @api.model
    def _find_matching_employee(self, username):
        return self.env['hr.employee'].search([
            ('work_email', '=ilike', f'{username}@%'),
            ('work_contact_id', '!=', False),
            ('work_contact_id.user_ids', '=', False),
            ('user_id', '=', False),
            ('active', '=', True),
        ], limit=1)

    # -------------------------------------------------------------------------
    # OVERRIDE METHODS
    # -------------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            login = vals.get('login')
            if not login:
                continue

            username = self.get_username(login)
            employee = self._find_matching_employee(username)
            if not employee:
                continue

            # 1) Vincular al empleado y reutilizar su partner
            vals['create_employee_id'] = employee.id
            if employee.work_contact_id:
                vals['partner_id'] = employee.work_contact_id.id

            # 2) Campos del mapa employee -> partner (heredado en res.users)
            for emp_field, partner_field in employee._get_mapped_fields().values():
                value = employee[emp_field]
                if value:
                    vals[partner_field] = value

        return super().create(vals_list)

    # @api.model
    # def default_get(self, fields):
    #     values = super(ResUsersExtended, self).default_get(fields)

    #     update_vals = {}
        
    #     langs = [code for code, _ in self.env['res.lang'].get_installed()]
        
    #     if 'es_ES' in langs:
    #         update_vals['lang'] = 'es_ES'

    #     update_vals['tz'] = 'America/Havana'

    #     if update_vals:
    #         values.update(update_vals)
        
    #     return values
        