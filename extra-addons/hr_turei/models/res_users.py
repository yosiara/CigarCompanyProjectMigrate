from odoo import api, models, fields, _
import logging

_logger = logging.getLogger(__name__)

class ResUsersExtended(models.Model):
    _inherit = 'res.users'

    can_edit = fields.Boolean(
        compute='_compute_can_edit',
        string='Can Edit',
    )

    def _compute_can_edit(self):
        can_edit = self.env.user.has_group('base.group_erp_manager')
        for rec in self:
            rec.can_edit = can_edit
            _logger.info(f"----------->>> {can_edit}")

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
        user_per_employee = {}
        for vals in vals_list:
            login = vals.get('login')
            if not login:
                continue
            username = self.get_username(login)

            employee = self._find_matching_employee(username)
            if not employee:
                continue
            user_per_employee[login] = employee

            partner = employee.work_contact_id
            if not partner:
                continue
            sync_vals = {'partner_id': partner.id, **partner.read(employee.READ_PARTNER_FIELDS)[0]}
            vals.update(sync_vals)

        users = super().create(vals_list)

        if user_per_employee:
            for user in users:
                employee = user_per_employee.get(user.login)
                if employee:
                    employee.user_id = user.id
        
        return users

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
        