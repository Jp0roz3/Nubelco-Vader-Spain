
# -*- coding: utf-8 -*-
{
    'name': 'Stock Quant Cost Info',
    'summary': 'Show the cost impact of stock quant adjustments (Odoo 18) and provide a standalone list view & PDF report',
    'version': '18.0.1.0.7',
    'author': 'Jean Perozo / Nubelco (ported from OCA)',
    'website': 'https://example.com',
    'category': 'Inventory/Inventory',
    'license': 'AGPL-3',
    'depends': ['stock'],
    'data': [
        'views/stock_quant_views.xml',
        'report/report.xml',
        'report/report_quant_cost_info.xml',
    ],
    'installable': True,
    'application': True,
}
