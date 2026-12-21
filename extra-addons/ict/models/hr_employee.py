import logging
from collections import defaultdict

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import re

_logger = logging.getLogger(__name__)

class ResUsersExtended(models.Model):
    _inherit = 'res.users'

    work_email   = fields.Char(readonly=True, user_writeable=False)
    work_phone   = fields.Char(readonly=True, user_writeable=False)
    mobile_phone = fields.Char(readonly=True, user_writeable=False)

class HrJob(models.Model):
    _inherit = 'hr.job'

    extension_ids = fields.One2many(comodel_name='ict.phone.extension', inverse_name='job_id', string='Phone Extensions')
    line_ids = fields.One2many(comodel_name='ict.mobile.line', inverse_name='job_id', string='Mobile Lines')

class HrDepartment(models.Model):
    _inherit = 'hr.department'

    extension_ids = fields.One2many(comodel_name='ict.phone.extension', inverse_name='department_id', string='Phone Extensions')

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    ict_employee_ids = fields.One2many(comodel_name='ict.employee', inverse_name='employee_id', string='ICT Employee')

    work_email = fields.Char(string='Work Email', compute='_compute_work_email', store=True, readonly=True)
    work_phone = fields.Char(string='Work Phone', compute='_compute_work_phone', store=True, readonly=True)
    mobile_phone = fields.Char(string='Mobile Phone', compute='_compute_mobile_phone', store=True, readonly=True)

    @classmethod
    def _get_mapped_fields(cls):
        mapping = dict(super()._get_mapped_fields())
        mapping['email'] = ('work_email', 'email')
        mapping['phone'] = ('work_phone', 'phone')
        return mapping

    # ============================================================
    # CONSTRAINTS
    # ============================================================
    @api.constrains('work_email')
    def _check_email(self):
        for record in self:
            if record.work_email and not re.match(r"[^@]+@[^@]+\.[^@]+", record.work_email):
                raise ValidationError("Invalid email format")

    # ============================================================
    # COMPUTE METHODS
    # ============================================================
    @api.depends('ict_employee_ids', 'ict_employee_ids.domain_id', 'ict_employee_ids.domain_user')
    def _compute_work_email(self):
        for emp in self:
            if not emp.ict_employee_ids:
                emp.work_email = False
                continue
            ict_emp = emp.ict_employee_ids[0]
            emp.work_email = f'{ict_emp.domain_user}@{ict_emp.domain_id.name}' if ict_emp.domain_user and ict_emp.domain_id else False

    @api.depends(
        'ict_employee_ids',
        'ict_employee_ids.extension_ids',
        'ict_employee_ids.extension_ids.number',
        'job_id',
        'job_id.extension_ids',
        'job_id.extension_ids.number',
        'department_id',
        'department_id.extension_ids',
        'department_id.extension_ids.number',
    )
    def _compute_work_phone(self):
        for emp in self:
            if emp.ict_employee_ids:
                ext_ids = emp.ict_employee_ids.extension_ids
            elif emp.job_id.extension_ids:
                ext_ids = emp.job_id.extension_ids
            else:
                ext_ids = emp.department_id.extension_ids
            numbers = ext_ids.mapped('number')
            emp.work_phone = ', '.join(numbers)

    @api.depends(
        'ict_employee_ids',
        'ict_employee_ids.line_ids',
        'ict_employee_ids.line_ids.number',
    )
    def _compute_mobile_phone(self):
        for emp in self:
            numbers = emp.ict_employee_ids.line_ids.mapped('number')
            emp.mobile_phone = ', '.join(numbers)