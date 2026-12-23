import logging
from collections import defaultdict
from odoo.exceptions import ValidationError

from odoo import models, fields, api, _

_logger = logging.getLogger(__name__)

class HrVersion(models.Model):
    _inherit = 'hr.version'

    job_depto_id = fields.Many2one(string='Job Depto', related='job_id.department_id', store=True)

    @api.constrains('department_id', 'job_id', 'job_depto_id')
    def _check_department_job_consistency(self):
        for version in self:
            if not version.job_depto_id:
                continue
            if version.job_depto_id != version.department_id:
                raise ValidationError(_("Inconsistency between the employee's department and the job's department."))

    @api.depends('job_id.name')
    def _compute_job_title(self):
        for version in self:
            version.job_title = version.job_id.name

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    registration_number = fields.Char(string='Registration Number')
    user_can_edit = fields.Boolean(related='user_id.can_edit')

    _registration_number_uniq = models.Constraint(
        "UNIQUE (registration_number)",
        "The registration number must be unique!",
    )

    def _sync_user_job_groups(self, user, old_job, new_job):
        """Aplica al usuario los grupos del puesto, respetando los grupos manuales."""
        if not user:
            return

        old_groups = old_job.access_group_ids if old_job else self.env['res.groups']
        new_groups = new_job.access_group_ids if new_job else self.env['res.groups']

        to_add = new_groups - old_groups
        to_remove = old_groups - new_groups

        # Proteger grupos base para acceso al sistema
        protected = (
            self.env.ref('base.group_user', raise_if_not_found=False)
            | self.env.ref('base.group_portal', raise_if_not_found=False)
        )
        to_remove -= protected

        cmds = [(4, g.id) for g in to_add] + [(3, g.id) for g in to_remove]
        if cmds:
            user.write({'group_ids': cmds})

    @api.depends('department_id', 'department_id.manager_id', 'department_id.parent_id', 'department_id.parent_id.manager_id')
    def _compute_parent_id(self):
        for employee in self:
            department = employee.department_id
            if not department:
                employee.parent_id = False
                continue
            # El empleado es manager → subimos al manager del depto padre
            employee.parent_id = department.parent_id.manager_id if employee == department.manager_id else department.manager_id

    @api.onchange('department_id')
    def _onchange_depto(self):
        if self.job_depto_id != self.department_id:
            self.job_id = False

    # -------------------------------------------------------------------------
    # Contact synchronization
    # -------------------------------------------------------------------------
    @classmethod
    def _get_mapped_fields(cls):
        return {
            'name':  ('name',       'name'),
            'job':   ('job_title',  'function'),
            'image': ('image_1920', 'image_1920'),
        }
    
    @classmethod
    def _get_fields(cls):
        return tuple(v[0] for v in cls._get_mapped_fields().values())

    @classmethod
    def _get_partner_fields(cls):
        return tuple(v[1] for v in cls._get_mapped_fields().values())
    
    @classmethod
    def _get_partner_vals(cls, e_vals: dict, p_vals: dict):
        """Obtiene los campos diferentes que serán propagados al partner"""
        sync_vals = {}

        for k, v in cls._get_mapped_fields().items():
            e_field, p_field = v
            if e_field not in e_vals or p_field not in p_vals:
                continue
            
            e_value = e_vals[e_field]
            p_value = p_vals[p_field]
            
            if k in ['image'] and not e_value: # Excluir valores vacios
                continue

            if e_value != p_value:
                sync_vals[p_field] = e_value 
        
        return sync_vals

    def _sync_partners(self):
        """Lee los campos mapeados del empleado y los propaga a work_contact_id"""
        e_fields = self._get_fields()
        p_fields = self._get_partner_fields()
        for emp in self:
            partner = emp.work_contact_id
            if not partner:
                continue
            e_vals = emp.read(e_fields)[0]
            p_vals = partner.read(p_fields)[0]
            changes = emp._get_partner_vals(e_vals, p_vals)
            if changes:
                partner.sudo().write(changes)
                _logger.info(f'---->> Contacto sincronizado')

    partner_sync_trigger = fields.Char(
        string='Partner Sync Trigger',
        compute='_compute_partner_sync_trigger',
        store=True,
    )

    @api.depends(lambda self: (*self._get_fields(), 'work_contact_id'))
    def _compute_partner_sync_trigger(self):
        self._sync_partners()
        for employee in self:
            employee.partner_sync_trigger = fields.Datetime.now()

    # -------------------------------------------------------------------------
    # OVERRIDE
    # -------------------------------------------------------------------------
    parent_id = fields.Many2one(compute='_compute_parent_id', store=True, readonly=True)

    def _remove_work_contact_id(self, user, employee_company):
        """ 
        It unlinks the previous employee's contact if the user is assigned to a new employee.
        If the contact is not being used by any user, it is also archived.
        """
        employee_company = employee_company or self.company_id.id
        # For employees with a user_id, the constraint (user can't be linked to multiple employees) is triggered
        old_partner_employee_ids = user.partner_id.employee_ids.filtered(lambda e:
            not e.user_id
            and e.company_id.id == employee_company
            and e != self
        )
        contacts_without_users = old_partner_employee_ids.work_contact_id.filtered(lambda partner: not partner.user_ids)
        res = super()._remove_work_contact_id(user, employee_company) # Desvincula partner
        if contacts_without_users:
            contacts_without_users.sudo().active = False # Archiva partner
            _logger.warning('Archived work contacts: %s', ', '.join(contacts_without_users.mapped('name')))
        return res

    @api.model_create_multi
    def create(self, vals_list):
        # Staffing
        job_counts = defaultdict(int)
        for vals in vals_list:
            job_id = vals.get('job_id')
            final_active = vals.get('active', True)
            if job_id and final_active:
                job_counts[job_id] += 1
        for job_id, count in job_counts.items():
            self.env['hr.job'].browse(job_id)._check_vacant_position(additional=count)
        return super().create(vals_list)

    def write(self, vals):
        unarchiving = vals.get('active') is True
        changing_job = 'job_id' in vals and vals['job_id']
        old_jobs = {emp.id: emp.job_id for emp in self} if 'job_id' in vals else {}
        
        # Staffing
        if unarchiving or changing_job:
            new_job_id = vals.get('job_id') if changing_job else None
            # Determinar por empleado si consume plaza y en qué job.
            job_counts = defaultdict(int)
            for emp in self:
                final_job_id = None
                final_active = vals.get('active', emp.active)
                if unarchiving and not emp.active:
                    # Se desarchiva: consume plaza en el nuevo puesto o en el actual.
                    final_job_id = new_job_id or emp.job_id.id
                elif changing_job and final_active and emp.job_id.id != new_job_id:
                    # Empleado activo que cambia de puesto: consume plaza en el nuevo.
                    final_job_id = new_job_id
                if final_job_id:
                    job_counts[final_job_id] += 1
            # Validar cada job destino con el conteo total.
            for job_id, count in job_counts.items():
                self.env['hr.job'].browse(job_id)._check_vacant_position(additional=count)
        
        res = super().write(vals)
        
        # Sincronizar grupos según puesto
        if 'job_id' in vals:
            for emp in self:
                if emp.user_id:
                    self._sync_user_job_groups(emp.user_id, old_jobs[emp.id], emp.job_id)
        elif 'user_id' in vals:
            for emp in self:
                if emp.user_id and emp.job_id:
                    self._sync_user_job_groups(emp.user_id, self.env['hr.job'], emp.job_id)

        return res

    # -------------------------------------------------------------------------
    # Calculate image from dms
    # -------------------------------------------------------------------------
    image_1920 = fields.Image(
        compute='_compute_image_from_dms',
        store=True,
    )
    has_real_photo = fields.Boolean(
        string='Has Real Photo',
        compute='_compute_has_real_photo',
        store=True,
    )

    @api.depends('image_1920')
    def _compute_has_real_photo(self):
        for emp in self:
            if not emp.image_1920:
                emp.has_real_photo = False
                continue
            
            # Buscamos el adjunto asociado al campo image_1920 de este empleado
            attachment = self.env['ir.attachment'].sudo().search([
                ('res_model', '=', 'hr.employee'),
                ('res_id', '=', emp.id),
                ('res_field', '=', 'image_1920'),
            ], limit=1)

            if not attachment:
                emp.has_real_photo = False
            else:
                # Si el mimetype es SVG, es el avatar generado (no foto real)
                emp.has_real_photo = attachment.mimetype != 'image/svg+xml'

    def _get_photo_directory(self):
        """Devuelve la carpeta de fotos del DMS o un recordset vacío."""
        return self.env.ref(
            'hr_turei.dms_directory_employee_photos',
            raise_if_not_found=False,
        )

    def _get_dms_photo(self):
        """Devuelve el dms.file que corresponde a la foto de este empleado."""
        self.ensure_one()
        photo_dir = self._get_photo_directory()
        if not photo_dir or not self.registration_number:
            return self.env['dms.file']

        documents = self.env['dms.file'].search([
            ('directory_id', '=', photo_dir.id),
            ('mimetype', 'ilike', 'image/%'),
            ('name', '=ilike', f'{self.registration_number}.%'),
        ], order='write_date desc', limit=2)

        if len(documents) > 1:
            _logger.warning(
                "Multiple photos for registration_number=%s: %s. The most recent one will be used.",
                self.registration_number, documents.mapped('name'),
            )
        return documents[:1]

    @api.depends('registration_number')
    def _compute_image_from_dms(self):
        for emp in self:
            doc = emp._get_dms_photo()
            if doc:
                emp.image_1920 = doc.image_1920
            elif emp.name:
                emp.image_1920 = emp._avatar_generate_svg()
            else:
                emp.image_1920 = False

    def _sync_photo_from_dms(self):
        """Fuerza la sincronización desde el DMS. Llamable desde cualquier sitio."""
        for emp in self:
            doc = emp._get_dms_photo()
            if doc:
                emp.image_1920 = doc.image_1920
            elif emp.name:
                emp.image_1920 = emp._avatar_generate_svg()
            else:
                emp.image_1920 = False

    @api.model
    def _sync_photo_by_registration_number(self, registration_number):
        """Atajo para localizar empleado(s) por código y sincronizar su foto."""
        if not registration_number:
            return self.browse()
        employee = self.search([('registration_number', '=', registration_number)], limit=1)
        if employee:
            employee._sync_photo_from_dms()
        return employee

    # -------------------------------------------------------------------------
    # Prepare Data
    # -------------------------------------------------------------------------
    def _action_prepare_data(self):
        """
        Sincronización completa:
        1. Configurar idioma y zona horaria
        2. Vincular usuarios
        3. Sincronizar datos con partners
        """
        _logger.info('========== INICIANDO SINCRONIZACIÓN DE EMPLEADOS ==========')
        
        employees = self.search([])
        users = self.user_id.search([])
        users_list = list(users)

        success_count = 0
        error_count = 0
        e_fields = self._get_fields()

        for employee in employees:
            try:
                _logger.info(f"-->> Procesando empleado: {employee.name} (Código: {employee.registration_number or 'Sin código'})")

                e_vals = employee.read(e_fields)[0]
                update_vals = {}

                # 2. Configuración regional específica para Cuba
                if employee.lang != 'es_ES':
                    update_vals['lang'] = 'es_ES'
                    _logger.info(f'---->> Idioma actualizado a Spanish/Español')
                if employee.tz != 'America/Havana':
                    update_vals['tz'] = 'America/Havana'
                    _logger.info(f'---->> Zona horaria actualizada a America/Havana')
                
                # 3. Vincular usuario si tiene email y no tiene usuario asignado
                if employee.work_email and not employee.user_id:
                    username = employee.work_email.split('@')[0].lower()
                    for i, user in enumerate(users_list):
                        if user.login == username:
                            update_vals['user_id'] = user.id
                            _logger.info(f'--->> Usuario vinculado: {user.login}')
                            del users_list[i]
                            break
                
                if update_vals:
                    employee.write(update_vals)
                    e_vals.update(update_vals)
                
                # 4. Sincronizar datos con el partner
                employee._sync_partners()

                success_count += 1

            except Exception as e:
                error_count += 1
                _logger.error(f'ERROR procesando empleado {employee.name}: {str(e)}')

        # Resumen final
        _logger.info('========== SINCRONIZACIÓN COMPLETADA ==========')
        _logger.info(f'Empleados procesados: {success_count}')
        _logger.info(f'Errores: {error_count}')

        return