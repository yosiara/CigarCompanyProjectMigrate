# -*- coding: utf-8 -*-
{
    'name': 'Calendar Turei',
    'version': '18.0',
    'author': 'Computer Science Specialist, '
    'Yosiel R. Arango Arencibia. ',
    'category': 'Productivity/Calendar',
    'license': 'LGPL-3',
    'sequence': 166,
    'summary': 'Customizing the calendar module for the Lázaro Peña Cigar Company. Holguín, Cuba',
    'description': """
Calendar Turei
===============

Customizing the calendar module for the Lázaro Peña Cigar Company. Holguín, Cuba.
    """,
    'depends': ['calendar', 'hr'],
    # 'auto_install': ['calendar'],
    'data': [
        # Security
        'security/calendar_turei_security.xml',
        'security/ir.access.csv',
        # Views
        'views/calendar_views.xml',
        'views/organizational_group_views.xml',
        'views/period_views.xml',
        'views/res_config_settings_views.xml',
        # Reports
        'reports/individual_plan_report.xml',
        # Wizard
        'wizard/individual_plan_wzd.xml',
    ],
    # 'assets': {
    #     'web.assets_backend': [
    #         'calendar_turei/static/src/views/calendar_filter_panel.js',
    #     ]
    # }
}