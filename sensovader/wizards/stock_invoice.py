# -*- coding: utf-8 -*-
from odoo import api, models


class StockInvoiceOnshipping(models.TransientModel):
    _inherit = 'stock.invoice.onshipping'

    def _get_invoice_line_values(self, *args, **kwargs):
        """Compatibilidad Odoo 18:
        - El tipo de factura se identifica por move_type (fallback a type si existe).
        - Mantiene la lógica original: copiar descuento/precio/impuestos desde SO/PO.
        - Soporta casos de KIT (bom_line_id) sin duplicar líneas.

        Nota: Este wizard normalmente proviene de módulos como stock_picking_invoicing.
        """
        values = super()._get_invoice_line_values(*args, **kwargs)

        invoice_values = kwargs.get('invoice_values')
        invoice = kwargs.get('invoice')
        moves = kwargs.get('moves')

        # Intento de extraer parámetros si vienen posicionales (compatibilidad)
        if invoice_values is None and len(args) >= 2 and isinstance(args[1], dict):
            invoice_values = args[1]
        if invoice is None and len(args) >= 3:
            invoice = args[2]
        if moves is None and len(args) >= 1:
            moves = args[0]

        invoice_values = invoice_values or {}
        inv_type = invoice_values.get('move_type') or invoice_values.get('type')

        # Sales invoice
        if inv_type in ('out_invoice', 'out_refund') and moves and moves.mapped('sale_line_id'):
            sale_line = moves.mapped('sale_line_id')[0]
            values.update({
                'discount': getattr(sale_line, 'discount', 0.0) or 0.0,
                'price_unit': sale_line.price_unit,
                'tax_ids': [(6, 0, sale_line.tax_id.ids)],
                'sale_line_ids': [(6, 0, moves.mapped('sale_line_id').ids)],
            })

        # Purchase invoice
        if inv_type in ('in_invoice', 'in_refund') and moves and getattr(moves, 'purchase_line_id', False):
            purchase_line = moves.purchase_line_id

            # Check if the product is a part of purchased KIT
            if getattr(moves, 'bom_line_id', False) and moves.product_id != purchase_line.product_id:
                if moves.bom_line_id.bom_id.product_tmpl_id == purchase_line.product_id.product_tmpl_id:
                    # Mark KIT line with helper key
                    values.update({
                        'product_id': purchase_line.product_id.id,
                        'fusion_kit_line': purchase_line.id,
                    })

            values.update({
                'discount': getattr(purchase_line, 'discount', 0.0) or 0.0,
                'price_unit': purchase_line.price_unit,
                'tax_ids': [(6, 0, purchase_line.taxes_id.ids)],
                'purchase_line_id': purchase_line.id,
            })

        return values

    def _create_invoice(self, invoice_values):
        """No crear múltiples líneas de factura para el mismo KIT."""
        invoice_lines, created_kit_lines = [], []
        for line in invoice_values.get('invoice_line_ids', []):
            # line expected as (0,0,vals)
            vals = line[2] if isinstance(line, (list, tuple)) and len(line) > 2 else {}
            kit_line = vals.get('fusion_kit_line')
            if not kit_line:
                invoice_lines.append(line)
            elif kit_line and kit_line not in created_kit_lines:
                vals.pop('fusion_kit_line', None)
                invoice_lines.append(line)
                created_kit_lines.append(kit_line)
            else:
                continue

        invoice_values['invoice_line_ids'] = invoice_lines
        return super()._create_invoice(invoice_values=invoice_values)
