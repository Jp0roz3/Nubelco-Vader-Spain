from odoo import api, models


class StockRule(models.Model):
    _inherit = "stock.rule"

    def _prepare_purchase_order_line(self, product_id, product_qty, product_uom, company_id, values, po):
        res = super()._prepare_purchase_order_line(product_id, product_qty, product_uom, company_id, values, po)
        date = po.date_order.date() if po.date_order else None
        seller = product_id.with_context(force_company=company_id.id)._select_seller(
            partner_id=values["supplier"].name,
            quantity=product_qty,
            date=date,
            uom_id=product_uom,
        )
        res.update(self._prepare_purchase_order_line_from_seller(seller))
        return res

    @api.model
    def _prepare_purchase_order_line_from_seller(self, seller):
        if not seller:
            return {}
        return {"discount": seller.discount}
