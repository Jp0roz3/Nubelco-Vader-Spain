# Copyright 2019 Tecnativa
# Copyright 2026 Migrated by Jean Perozo (requested)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    'name': 'Stock Inventory Cost Info',
    'summary': 'Shows the cost of the inventory adjustments',
    'version': '18.0.1.0.2',
    'author': 'Tecnativa, Odoo Community Association (OCA)',
    'website': 'https://github.com/OCA/stock-logistics-warehouse',
    'category': 'Warehouse',
    'depends': ['stock'],
    'data': [
        'views/stock_quant_views.xml',
        'report/report.xml',
        'report/report_stockinventory.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'license': 'AGPL-3',
    'installable': True,
    'application': False,
}
