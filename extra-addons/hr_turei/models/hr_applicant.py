import logging
from collections import defaultdict

from odoo import api, models, fields, _

_logger = logging.getLogger(__name__)

class HrApplicant(models.Model):
    _inherit = 'hr.applicant'

    # -------------------------------------------------------------------------
    # DATOS PERSONALES
    # -------------------------------------------------------------------------
    age = fields.Integer(string='Age')
    gender = fields.Selection(
        selection=[
            ('male', 'Male'),
            ('female', 'Female'),
        ],
        string='Gender',
    )
    marital_status = fields.Selection(
        selection=[
            ('single', 'Single'),
            ('married', 'Married'),
            ('divorced', 'Divorced'),
            ('widowed', 'Widowed'),
            ('consensual_union', 'Consensual Union'),
        ],
        string='Marital Status',
    )
    birthplace = fields.Char(string='Birthplace')
    identity_number = fields.Char(string='Identity Number')
    home_address = fields.Char(string='Home Address')
    municipality = fields.Char(string='Municipality')
    province = fields.Char(string='Province')

    # Organizaciones a las que pertenece
    belongs_pcc = fields.Boolean(string='PCC')
    belongs_ujc = fields.Boolean(string='UJC')
    belongs_cdr = fields.Boolean(string='CDR')
    belongs_fmc = fields.Boolean(string='FMC')
    belongs_bpd = fields.Boolean(string='BPD')
    belongs_ur = fields.Boolean(string='UR')
    belongs_ctc = fields.Boolean(string='CTC')
    other_organizations = fields.Char(string='Other Organizations')

    # Tallas
    shoe_size = fields.Char(string='Shoe Size')
    skirt_pants_size = fields.Char(string='Skirt/Pants Size')
    blouse_shirt_size = fields.Char(string='Blouse/Shirt Size')

    # Datos familiares
    family_member_ids = fields.One2many(
        comodel_name='hr.applicant.family.member',
        inverse_name='applicant_id',
        string='Family Members',
        copy=True,
    )

    # -------------------------------------------------------------------------
    # NIVEL DE ESCOLARIDAD
    # -------------------------------------------------------------------------
    educational_level = fields.Selection(
        selection=[
            ('chiv', 'Chiv.'),
            ('technical_medium', 'Technical Medium'),
            ('2nd_grade', '2nd Grade'),
            ('9th_grade', '9th Grade'),
            ('6th_grade', '6th Grade'),
            ('illiterate', 'Illiterate'),
        ],
        string='Educational Level',
    )
    specialty = fields.Char(string='Specialty')
    other_studies = fields.Text(string='Other Studies')
    self_taught_knowledge = fields.Text(string='Self-taught Knowledge and Skills')

    # -------------------------------------------------------------------------
    # DATOS LABORALES
    # -------------------------------------------------------------------------
    currently_employed = fields.Boolean(string='Currently Employed')
    years_of_experience = fields.Integer(string='Years of Work Experience')
    current_workplace = fields.Char(string='Current Workplace')
    work_address = fields.Char(string='Work Address')
    work_phone = fields.Char(string='Work Phone')
    work_municipality = fields.Char(string='Work Municipality')
    work_province = fields.Char(string='Work Province')
    current_position = fields.Char(string='Current Position')
    current_salary = fields.Float(string='Current Salary')

    # Historial de otros centros laborales
    work_experience_ids = fields.One2many(
        comodel_name='hr.applicant.work.experience',
        inverse_name='applicant_id',
        string='Work Experience',
        copy=True,
    )

    # -------------------------------------------------------------------------
    # OTROS DATOS DE INTERÉS
    # -------------------------------------------------------------------------
    last_resignation_reason = fields.Text(string='Reason for Last Resignation')
    has_held_management_position = fields.Boolean(string='Has Held Management Position')

    # Cargos de dirección
    management_position_ids = fields.One2many(
        comodel_name='hr.applicant.management.position',
        inverse_name='applicant_id',
        string='Management Positions',
        copy=True,
    )

    work_achievements = fields.Text(string='Work Achievements')
    # motivation_for_position = fields.Text(string='Motivation for Position')

    # -------------------------------------------------------------------------
    # OVERRIDE METHODS
    # -------------------------------------------------------------------------
    def write(self, vals):
        unarchiving = vals.get('active') is True
        changing_job = 'job_id' in vals
        changing_stage = 'stage_id' in vals

        if not (unarchiving or changing_job or changing_stage):
            return super().write(vals)

        if changing_stage:
            if vals['stage_id']:
                new_stage_hired = self.env['hr.recruitment.stage'].browse(vals['stage_id']).hired_stage
            else:
                new_stage_hired = False
        else:
            new_stage_hired = None  # None = "sin cambio"

        job_counts = defaultdict(int)
        for app in self:
            # Estado final tras el write.
            final_active = vals.get('active', app.active)
            final_job_id = vals['job_id'] if changing_job else app.job_id.id
            final_hired = new_stage_hired if changing_stage else app.stage_id.hired_stage

            # ¿Consumía plaza antes del write?
            old_consumed = app.active and app.stage_id.hired_stage and not app.employee_id

            # ¿Consumirá plaza después del write?
            new_consumed = final_active and final_hired and not app.employee_id

            # Solo valida si va a consumir plaza o migró a un job distinto.
            if not new_consumed:
                continue
            if old_consumed and final_job_id == app.job_id.id:
                continue
            if final_job_id:
                job_counts[final_job_id] += 1

        for job_id, count in job_counts.items():
            self.env['hr.job'].browse(job_id)._check_vacant_position(additional=count)

        return super().write(vals)

    # def create_employee_from_applicant(self):
    #     self.ensure_one()
    #     self = self.with_context(from_applicant_hire=True)
    #     return super(HrApplicant, self).create_employee_from_applicant()

class HrCandidateFamilyMember(models.Model):
    _name = 'hr.applicant.family.member'
    _description = 'Candidate Family Member'

    applicant_id = fields.Many2one(
        comodel_name='hr.applicant',
        string='Candidate',
        required=True,
        ondelete='cascade',
    )
    relation_type = fields.Selection(
        selection=[
            ('father', 'Father'),
            ('mother', 'Mother'),
            ('spouse', 'Spouse'),
            ('cohabitant', 'Cohabitant'),
            ('child', 'Child'),
        ],
        string='Relation Type',
        required=True,
    )
    name = fields.Char(string='Name')
    alive = fields.Boolean(string='Alive')
    age = fields.Integer(string='Age')
    relationship = fields.Char(string='Relationship')


class HrCandidateWorkExperience(models.Model):
    _name = 'hr.applicant.work.experience'
    _description = 'Candidate Work Experience'

    applicant_id = fields.Many2one(
        comodel_name='hr.applicant',
        string='Candidate',
        required=True,
        ondelete='cascade',
    )
    company_name = fields.Char(string='Company Name')
    position = fields.Char(string='Position')
    date_from = fields.Date(string='From')
    date_to = fields.Date(string='To')
    current = fields.Boolean(string='Current')


class HrCandidateManagementPosition(models.Model):
    _name = 'hr.applicant.management.position'
    _description = 'Candidate Management Position'

    applicant_id = fields.Many2one(
        comodel_name='hr.applicant',
        string='Candidate',
        required=True,
        ondelete='cascade',
    )
    company_name = fields.Char(string='Company Name')
    position = fields.Char(string='Position')
    date_from = fields.Date(string='From')
    date_to = fields.Date(string='To')