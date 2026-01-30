# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestStockInventoryCostInfo(TransactionCase):

    def setUp(self):
        super().setUp()
        product_obj = self.env['product.product']
        self.product_1 = product_obj.create({'name': 'product test 1', 'type': 'product', 'standard_price': 1000})
        self.product_2 = product_obj.create({'name': 'product test 2', 'type': 'product', 'standard_price': 2000})
        self.location = self.env.ref('stock.warehouse0').lot_stock_id
        Quant = self.env['stock.quant'].sudo()
        self.q1 = Quant.create({'product_id': self.product_1.id, 'location_id': self.location.id, 'quantity': 0.0, 'inventory_quantity': 10.0})
        self.q2 = Quant.create({'product_id': self.product_2.id, 'location_id': self.location.id, 'quantity': 0.0, 'inventory_quantity': 20.0})

    def test_compute_adjustment_cost(self):
        self.assertEqual(self.q1.adjustment_cost, 10000)
        self.assertEqual(self.q2.adjustment_cost, 40000)
