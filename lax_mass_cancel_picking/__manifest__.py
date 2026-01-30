# -*- coding: utf-8 -*-
{
    'name': 'Mass Cancel Picking',
    'summary': "Cancel or Set to Draft Picking / Sales / Purchases / Invoices in bulk",
    'author': 'Laxicon Solution',
    'website': 'https://www.laxicon.in',
    'sequence': 101,
    'support': 'info@laxicon.in',
    'category': 'Inventory/Inventory',
    'version': '18.0.1.0.0',
    'license': 'LGPL-3',
    'description': "This module allows to Cancel or Set to Draft Picking.",
    'depends': ['stock', 'sale_stock'],
    'data': [
        'security/ir.model.access.csv',
        'views/stock_picking_view.xml',
        'wizard/bulk_cancel_picking_views.xml',
        'wizard/bulk_set_to_draft.xml',
    ],
    'images': ['static/description/banner.png'],
    'installable': True,
    'auto_install': False,
    'application': True,
}
