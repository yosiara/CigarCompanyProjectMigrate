from odoo import models, api

class DmsFile(models.Model):
    _inherit = 'dms.file'

    def _push_photo_to_employee(self):
        """Avisa a hr.employee de que un archivo relevante cambió."""
        photo_dir = self.env.ref(
            'hr_turei.dms_directory_employee_photos',
            raise_if_not_found=False
        )
        if not photo_dir:
            return
        for record in self:
            if (record.directory_id.id != photo_dir.id
                    or not record.mimetype
                    or not record.mimetype.startswith('image/')):
                continue
            base_name = record.name.rsplit('.', 1)[0]
            self.env['hr.employee']._sync_photo_by_registration_number(base_name)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._push_photo_to_employee()
        return records

    def write(self, vals):
        res = super().write(vals)
        if any(k in vals for k in ('content', 'name', 'mimetype', 'directory_id')):
            self._push_photo_to_employee()
        return res