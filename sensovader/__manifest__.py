
# -*- coding: utf-8 -*-
{
    "name": "Sensovader",
    "summary": "Integraciones AYCO + Servicios (SOAP/REST) con salvaguardas por ambiente",
    "version": "18.0.1.0.0",
    "category": "Tools",
    "author": "Jean Perozo il□Nubelco",
    "website": "https://tu-sitio-ejemplo",
    "license": "LGPL-3",
    "depends": ["base", "mail", "account", "sale"],
    "external_dependencies": {"python": ["pycountry", "cachetools"]},
    "data": [
        # 1) Seguridad (primero SIEMPRE)
        "security/security.xml",
        "security/ir.model.access.csv",

        # 2) Acciones / Menús / Vistas
        "web_service/service_views/ayco_settings.xml",
        "web_service/service_views/machine_history.xml",
        "web_service/service_views/set_materiales_servicio.xml",
        "web_service/service_views/set_parte_horas.xml",

        # 3) QWeb templates
        "web_service/templates/articulo.xml",
        "web_service/templates/machine.xml",
        "web_service/templates/error_template.xml",

        # 4) Data (defaults)
        "web_service/data/ayco_api_settings.xml",

        # 5) Cron al final
        "web_service/data/ayco_cron.xml",
    ],
    "installable": True,
    "application": True,
    "auto_install": False
}
