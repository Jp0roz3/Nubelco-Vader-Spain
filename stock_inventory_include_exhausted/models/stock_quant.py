
from odoo import api, models


class StockQuant(models.Model):
    _inherit = "stock.quant"

    @api.model
    def _include_exhausted_quants(self, product_ids, location_ids, company_id):
        """Create missing quants at 0 for (product, location) pairs.

        This mirrors the v13 behavior where missing inventory lines were generated
        with theoretical_qty=0 when include_exhausted was enabled. (v13 logic) [2](https://exondynamics-my.sharepoint.com/personal/jean_perozo_nubelco_com/Documents/Archivos%20de%20Microsoft%C2%A0Copilot%20Chat/stock_inventory.py)
        """
        if not product_ids or not location_ids:
            return self.env["stock.quant"]

        domain = [
            ("product_id", "in", product_ids),
            ("location_id", "in", location_ids),
        ]
        # company_id on quant exists in modern Odoo; keep filter safe:
        if company_id:
            domain += [("company_id", "=", company_id)]

        existing = self.search(domain)
        existing_pairs = {(q.product_id.id, q.location_id.id) for q in existing}

        vals_list = []
        for pid in product_ids:
            for lid in location_ids:
                if (pid, lid) not in existing_pairs:
                    vals_list.append({
                        "product_id": pid,
                        "location_id": lid,
                        "company_id": company_id,
                        "quantity": 0.0,
                    })

        created = self.create(vals_list) if vals_list else self.env["stock.quant"]
        return existing | created
