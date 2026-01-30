
# -*- coding: utf-8 -*-
import logging
import random
import string

from odoo import api, fields, models
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class SensovaderReferenciasCompatibles(models.Model):
    _name = 'sensovader.producto_referencia_compatible'
    _description = 'Referencia compatible'

    name = fields.Char('Nombre')


class SensovaderProducto(models.Model):
    _inherit = 'product.template'

    # SVUR = Senso Vader Unique Reference (código corto aleatorio)
    codigo = fields.Char(string='SVUR', help='VUR Senso Vader Unique Reference', copy=False)
    marca = fields.Char()
    descartar_stock = fields.Boolean()
    is_machine = fields.Boolean(string='Es una máquina')

    referencia_interna = fields.Char('Referencia interna', copy=False)
    referencia_general = fields.Char('Referencia general', copy=False)

    referencias_compatibles = fields.Many2many(
        'sensovader.producto_referencia_compatible',
        'ref_compatible_product_rel',
        'product_id',
        'ref_compatible_id',
        string='Referencias compatibles',
    )

    equivalent_product_ids = fields.Many2many(
        'product.product',
        relation='product_template_equivalent_product_rel',
        column1='product_tmpl_id',
        column2='product_id',
        string='Referencias equivalentes',
    )

    user_mod_precio_id = fields.Many2one(
        'res.users',
        string='Cambio precio',
        copy=False,
        readonly=True,
        help='Usuario que realizó el último cambio de precio.'
    )
    fecha_ult_precio = fields.Datetime(
        string='Fecha cambio precio',
        copy=False,
        readonly=True,
        help='Fecha en que se modificó el precio.'
    )

    calle = fields.Char(string='Calle')
    estanteria = fields.Char(string='Estantería')

    # -----------------------------
    # Validaciones de unicidad
    # -----------------------------
    @api.constrains('codigo')
    def _check_code_svur(self):
        for product in self:
            if product.codigo:
                # Único por compañía
                product_ids = self.env['product.template'].search([
                    ('codigo', '=', product.codigo),
                    ('company_id', '=', product.company_id.id),
                ], limit=2)
                if len(product_ids) > 1:
                    raise ValidationError(f"Código {product.codigo} existe.")

    @api.constrains('default_code')
    def _check_default_code(self):
        for product in self:
            if product.default_code:
                product_ids = self.env['product.template'].search([
                    ('default_code', '=', product.default_code),
                    ('company_id', '=', product.company_id.id),
                ], limit=2)
                if len(product_ids) > 1:
                    raise ValidationError(f"Código {product.default_code} existe.")

    # -----------------------------
    # Generadores de códigos
    # -----------------------------
    def _generate_internal_reference(self, company_id=None):
        """Genera referencia interna corta tipo SV-12AB usando el prefijo de la compañía si existe."""
        company = company_id and self.env['res.company'].browse(company_id) or self.env.company
        pref = company.prefijo_codigo_loco or 'SV'
        return (
            pref + '-' +
            random.choice(string.digits) + random.choice(string.digits) +
            random.choice(string.ascii_uppercase) + random.choice(string.ascii_uppercase)
        )

    def _set_codigo_loco(self):
        """Asigna referencia_interna única por base de datos (no por compañía)."""
        for producto in self:
            unico = False
            while not unico:
                ref = producto._generate_internal_reference(producto.company_id.id if producto.company_id else None)
                if not self.env['product.template'].search_count([('referencia_interna', '=', ref)]):
                    producto.referencia_interna = ref
                    unico = True

    # -----------------------------
    # CRUD overrides
    # -----------------------------
    @api.model_create_multi
    def create(self, vals_list):
        # Registrar usuario/fecha al cambiar precio en la creación
        for vals in vals_list:
            if 'list_price' in vals:
                vals.update({
                    'user_mod_precio_id': self.env.user.id,
                    'fecha_ult_precio': fields.Datetime.now(),
                })
        records = super().create(vals_list)
        if records:
            records._set_codigo_loco()
        return records

    def write(self, vals):
        # Registrar usuario/fecha al cambiar precio en la edición
        if 'list_price' in vals:
            vals.update({
                'user_mod_precio_id': self.env.user.id,
                'fecha_ult_precio': fields.Datetime.now(),
            })

        # Si cambia la compañía, primero persistimos y luego regeneramos la referencia interna
        if 'company_id' in vals:
            res = super().write(vals)
            self._set_codigo_loco()
            return res

        return super().write(vals)

    @api.model
    def default_get(self, fields_list):
        """Genera SVUR por defecto y se asegura de que sea único por compañía."""
        res = super().default_get(fields_list)
        tCodigo = self.generar_barcode()
        while self.env['product.template'].sudo().search_count([('codigo', '=', tCodigo)]):
            tCodigo = self.generar_barcode()
        res['codigo'] = tCodigo
        return res

    def re_generar_codigo(self):
        """Permite regenerar SVUR manualmente desde botón (si lo añades a la vista)."""
        for product in self:
            tCodigo = self.generar_barcode()
            while self.env['product.template'].sudo().search_count([('codigo', '=', tCodigo)]):
                tCodigo = self.generar_barcode()
            product.codigo = tCodigo

    def generar_barcode(self):
        """Crea un código SVUR del tipo SV12AB."""
        digits = string.digits
        letters = string.ascii_letters
        tRes = 'SV' + ''.join((random.choice(digits) for _ in range(2))) + ''.join((random.choice(letters) for _ in range(2)))
        return tRes.upper()

    def action_update_quantity_on_hand(self):
        """Propaga contexto para que el wizard de cantidades no requiera serie."""
        action = super().action_update_quantity_on_hand()
        action.setdefault('context', {})
        action['context']['serie_no_requerida'] = True
        return action


class SensovaderProductProduct(models.Model):
    _inherit = 'product.product'

    is_machine = fields.Boolean(string='Es una máquina', related='product_tmpl_id.is_machine', store=False)

    @api.model_create_multi
    def create(self, vals_list):
        # Se preserva el comportamiento base (uom, etc.)
        return super().create(vals_list)

    def get_product_multiline_description_sale(self):
        """Devuelve nombre + descripción de venta en múltiples líneas."""
        self.ensure_one()
        name = self.name or ''
        if self.description_sale:
            name += '\n' + self.description_sale
        return name

    def get_formview_action(self, access_uid=None):
        """Si solo hay una variante, redirige a la vista del template (comportamiento legacy)."""
        res = super().get_formview_action(access_uid=access_uid)
        if self and self.product_tmpl_id and len(self.product_tmpl_id.product_variant_ids) == 1:
            res.update({'res_model': 'product.template', 'res_id': self.product_tmpl_id.id})
        return res

    def get_formview_id(self, access_uid=None):
        """Misma idea: usa vista de template si solo hay una variante."""
        if self and self.product_tmpl_id and len(self.product_tmpl_id.product_variant_ids) == 1:
            return self.env.ref('product.product_template_only_form_view').id
        return super().get_formview_id(access_uid=access_uid)

    @api.model
    def load_views(self, views, options=None):
        """Redirige vistas de variante a vistas de template (comportamiento legacy)."""
        # Nota: si self es vacío, delega al template del entorno
        return self.product_tmpl_id.load_views(views=views, options=options)


class SensovaderProductoCategoria(models.Model):
    _inherit = 'product.category'

    codigo = fields.Char()


class SensovaderProductoListaMaterial(models.Model):
    _inherit = 'mrp.bom'
    # Los métodos de sincronización anteriores se conservan en el módulo original.
    # Se recomienda migrarlos a jobs/cron o a un servicio de integración.
    # (Aquí puedes añadir hooks si hace falta)
