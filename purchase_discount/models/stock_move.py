from odoo import models


class StockMove(models.Model):
    _inherit = "stock.move"

    def _get_price_unit(self):
        if hasattr(self.env, "ocb"):
            return super()._get_price_unit()
        backup = False
        po_line = self.purchase_line_id.sudo()
        if po_line and self.product_id == po_line.product_id:
            price = po_line._get_discounted_price_unit()
            if price != po_line.price_unit:
                backup = po_line.price_unit
                po_line.sudo().price_unit = price
        res = super()._get_price_unit()
        if backup is not False:
            po_line.sudo().price_unit = backup
        return res
