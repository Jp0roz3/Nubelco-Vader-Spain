{
    'name': 'Nubedoo Facturas en Flota',
    'version': '18.0.1.0.11',
    'author': 'Nubelco',
    'maintainer': 'Nubelco',
    'website': 'https://www.nubelco.com',
    'license': 'AGPL-3',
    'category': 'Fleet',
    'summary': 'Facturación desde contratos y servicios de Flota (Odoo 18).',
    'depends': ['fleet', 'account'],
    'data': [
        'data/ir_cron_data.xml',
        'views/fleet_views.xml',
    ],
    'installable': True,
}
