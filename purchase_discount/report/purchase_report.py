from odoo import fields, models


class PurchaseReport(models.Model):
    _inherit = "purchase.report"

    discount = fields.Float(string="Discount (%)", digits="Discount", group_operator="avg")

    def _select_additional_fields(self):
        sup = super(PurchaseReport, self)
        if not hasattr(sup, "_select_additional_fields"):
            return {}
        res = sup._select_additional_fields()
        res["discount"] = "l.discount"
        return res

    def _get_discounted_price_unit_exp(self):
        return "(1.0 - COALESCE(l.discount, 0.0) / 100.0) * l.price_unit"

    def _select(self):
        sup = super(PurchaseReport, self)
        if not hasattr(sup, "_select"):
            return ""
        res = sup._select()
        if "l.price_unit" in res:
            res = res.replace("l.price_unit", self._get_discounted_price_unit_exp())
        res += ", l.discount AS discount"
        return res

    def _group_by(self):
        sup = super(PurchaseReport, self)
        if not hasattr(sup, "_group_by"):
            return ""
        res = sup._group_by()
        if ", l.discount" not in res:
            res += ", l.discount"
        return res
