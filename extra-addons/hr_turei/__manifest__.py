# -*- coding: utf-8 -*-
{
    'name': 'Hr Turei',
    'version': '18.0',
    'author': 'Computer Science Specialist, '
    'Yosiel R. Arango Arencibia. ',
    'category': 'Human Resources',
    "license": "LGPL-3",
    'sequence': 5,
    'summary': 'Human Resources Customization for the Lázaro Peña Cigar Company. Holguín, Cuba.',
    'description': """
Hr Turei
=========

Human Resources Customization for the Lázaro Peña Cigar Company. Holguín, Cuba.
    """,
    'depends': ['base', 'hr', 'hr_recruitment', 'resource', 'dms'],
    'auto_install': ['hr'],
    'data': [
        # Data
        'data/departments_data.xml',
        'data/jobs_data.xml',
        'data/dms_data.xml',
        'data/cron_data.xml',
        'data/hr_staffing_plan_sequence_data.xml',
        # Security
        'security/staffing_groups.xml',
        'security/ir.access.csv',
        # Views
        'views/hr_employee_views.xml',
        # 'views/res_user_views.xml',
        'views/hr_applicant_views.xml',
        'views/hr_job_views.xml',
        'views/hr_staffing_plan_views.xml',
        'views/hr_department_views.xml',
        'views/hr_staffing_plan_line_views.xml',
        'views/res_company_views.xml',
        # Report
        'report/hr_staffing_plan_report.xml',
    ],
}