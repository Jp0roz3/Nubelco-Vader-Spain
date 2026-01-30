
from odoo import _, api, fields, models


class StockIncludeExhaustedWizard(models.TransientModel):
    _name = "stock.include.exhausted.wizard"
    _description = "Include Exhausted Products in Physical Inventory"

    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
    )
    location_ids = fields.Many2many(
        "stock.location",
        string="Locations",
        domain=[("usage", "=", "internal")],
        help="If empty, warehouse stock locations will be used.",
    )
    include_child_locations = fields.Boolean(
        string="Include Child Locations",
        default=True,
    )
    product_ids = fields.Many2many(
        "product.product",
        string="Products",
        domain=[("type", "=", "product"), ("active", "=", True)],
        help="If empty, all storable products will be considered.",
    )

    def _get_locations(self):
        self.ensure_one()
        locations = self.location_ids
        if not locations:
            # Same idea as v13 fallback: warehouses of the company -> lot_stock_id [2](https://exondynamics-my.sharepoint.com/personal/jean_perozo_nubelco_com/Documents/Archivos%20de%20Microsoft%C2%A0Copilot%20Chat/stock_inventory.py)
            warehouses = self.env["stock.warehouse"].search([("company_id", "=", self.company_id.id)])
            locations = warehouses.mapped("lot_stock_id")

        if self.include_child_locations and locations:
            # Expand to child internal locations
            child_locations = self.env["stock.location"].search([
                ("id", "child_of", locations.ids),
                ("usage", "=", "internal"),
            ])
            locations |= child_locations

        return locations

    def _get_products(self):
        self.ensure_one()
        if self.product_ids:
            return self.product_ids

        # Fixing the v13 domain intention: company is current OR False, storable, active. [2](https://exondynamics-my.sharepoint.com/personal/jean_perozo_nubelco_com/Documents/Archivos%20de%20Microsoft%C2%A0Copilot%20Chat/stock_inventory.py)
        products = self.env["product.product"].search([
            "|",
            ("company_id", "=", self.company_id.id),
            ("company_id", "=", False),
            ("type", "=", "product"),
            ("active", "=", True),
        ])
        return products

    def action_include_exhausted(self):
        self.ensure_one()
        locations = self._get_locations()
        products = self._get_products()

        quants = self.env["stock.quant"]._include_exhausted_quants(
            products.ids,
            locations.ids,
            self.company_id.id,
        )

        # Open list of quants filtered to the scope we prepared
        # Inventory adjustments in Odoo are done through Inventory/Physical Inventory UI. [3](https://www.odoo.com/documentation/18.0/applications/inventory_and_mrp/inventory/warehouses_storage/inventory_management/count_products.html)
        # Inventory quantities are applied through quant inventory mechanisms (action_apply_inventory flow exists). [5](https://github.com/odoo/odoo/pull/83958)
        return {
            "type": "ir.actions.act_window",
            "name": _("Physical Inventory (Include Exhausted)"),
            "res_model": "stock.quant",
            "view_mode": "list,form",
            "domain": [
                ("id", "in", quants.ids),
            ],
            # inventory_mode is commonly used to allow counted qty fields in quant views
            # (inventory_quantity is only accessible in inventory mode logic). [5](https://github.com/odoo/odoo/pull/83958)
            "context": dict(self.env.context, inventory_mode=True),
        }
