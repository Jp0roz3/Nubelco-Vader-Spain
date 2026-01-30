
# Copyright 2026
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

{
    "name": "Inventory Include Exhausted",
    "summary": "Include exhausted (zero qty) products in Physical Inventory adjustments.",
    "version": "18.0.1.0.0",
    "category": "Warehouse",
    "license": "AGPL-3",
    "author": "Tecnativa, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/stock-logistics-warehouse",
    "depends": ["stock"],
    "data": [
        "views/include_exhausted_wizard_view.xml",
        "views/stock_quant_action.xml",
    ],
    "installable": True,
}
