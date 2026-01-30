from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def _add_supplier_to_product(self):
        self.ensure_one()
        po_line_map = {line.product_id.product_tmpl_id.id: line for line in self.order_line}
        return super(PurchaseOrder, self.with_context(po_line_map=po_line_map))._add_supplier_to_product()


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    discount = fields.Float(string="Discount (%)", digits="Discount")

    _sql_constraints = [
        ("discount_limit", "CHECK (discount <= 100.0)", "Discount must be lower than 100%."),
    ]

    @api.depends("discount")
    def _compute_amount(self):
        return super()._compute_amount()

    def _prepare_compute_all_values(self):
        vals = super()._prepare_compute_all_values()
        vals.update({"price_unit": self._get_discounted_price_unit()})
        return vals

    def _get_discounted_price_unit(self):
        self.ensure_one()
        if self.discount:
            return self.price_unit * (1 - self.discount / 100)
        return self.price_unit

    def _get_stock_move_price_unit(self):
        if hasattr(self.env, "ocb"):
            return super()._get_stock_move_price_unit()
        backup = False
        price = self._get_discounted_price_unit()
        if price != self.price_unit:
            backup = self.price_unit
            self.with_context(purchase_discount=True).price_unit = price
        res = super()._get_stock_move_price_unit()
        if backup is not False:
            self.with_context(purchase_discount=True).price_unit = backup
        return res

    @api.onchange("product_qty", "product_uom")
    def _onchange_quantity(self):
        res = super()._onchange_quantity()
        if self.product_id:
            date = self.order_id.date_order.date() if self.order_id.date_order else None
            seller = self.product_id._select_seller(
                partner_id=self.partner_id,
                quantity=self.product_qty,
                date=date,
                uom_id=self.product_uom,
            )
            self._apply_value_from_seller(seller)
        return res

    @api.model
    def _apply_value_from_seller(self, seller):
        if not seller:
            return
        self.discount = seller.discount

    def _prepare_account_move_line(self, *args, **kwargs):
        vals = super()._prepare_account_move_line(*args, **kwargs)
        vals["discount"] = self.discount
        return vals
