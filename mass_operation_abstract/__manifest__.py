# -*- coding: utf-8 -*-
{
    'name': 'Mass Operation Abstract',
    'version': '18.0.1.0.6',
    'author': 'GRAP, Odoo Community Association (OCA)',
    'summary': 'Abstract Tools used for modules that realize operation on many items',
    'category': 'Tools',
    'website': 'https://github.com/OCA/server-ux',
    'license': 'AGPL-3',
    'depends': ['base'],
    'data': [
        'views/menu.xml',
        'views/view_mass_operation_mixin.xml',
        'views/view_mass_operation_wizard_mixin.xml',
    ],
    'demo': ['demo/res_groups.xml'],
    'installable': True,
    'application': False,
}
