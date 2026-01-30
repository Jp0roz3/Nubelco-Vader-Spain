# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class SensovaderContacto(models.Model):
    _inherit = 'res.partner'

    linea = fields.Char()
    codigo = fields.Char()
    dia_pago = fields.Integer()
    dia_pago2 = fields.Integer()
    tipo = fields.Char()
    notas_documento = fields.Html()
    machine_ids = fields.One2many('machine.sheet', 'last_customer', string='Máquinas')

    def name_get(self):
        if 'no_parent_name' in self._context:
            names = []
            selection = dict(self.fields_get(['type'])['type']['selection'])
            for record in self:
                if record.type in ['invoice', 'delivery', 'other', 'private'] and not record.name:
                    name = selection.get(record.type, record.type)
                    names.append((record.id, f"{name}"))
                else:
                    names.append((record.id, "%s" % (record.name if record.name else record._get_name())))
            return names
        return super().name_get()

    @api.model
    def load_views(self, views, options=None):
        # Permite forzar vistas por contexto
        if 'tree_view_ref' in self._context or 'form_view_ref' in self._context:
            for v in views:
                if v[1] == 'form' and self._context.get('form_view_ref'):
                    v[0] = self.env.ref(self._context['form_view_ref']).id
                if v[1] in ('list', 'tree') and self._context.get('tree_view_ref'):
                    v[0] = self.env.ref(self._context['tree_view_ref']).id
        return super().load_views(views=views, options=options)

    def sincronizar_anterior(self):
        # Importar clientes
        sql = "Select CODIGO,CIF,NOMBRE,NOMBRE2,DIRECCION,CODPOST,POBLACION,PROVINCIA,PAIS,EMAIL_F,FPAG,DIAPAG,DIAPAG2,OBSERVACIO from clientes"
        lista = self.env['sensovader.sincronizar'].consultar(sql, '2021KE')
        for elemento in lista:
            valores = {
                'company_id': 1,
                'company_type': 'company',
                'codigo': str(elemento[0]).strip(),
                'name': str(elemento[2]).strip(),
                'comercial': str(elemento[3]).strip(),
                'street': str(elemento[4]).strip(),
                'zip': str(elemento[6]).strip(),
                'city': str(elemento[7]).strip(),
                'email': str(elemento[9]).strip(),
                'dia_pago': elemento[11],
                'dia_pago2': elemento[12],
                'country_id': 68,
                'comment': str(elemento[13]).strip(),
            }
            nif = str(elemento[1]).strip() if elemento[1] else ''
            tNif = f"ES{nif}"
            if nif and self.env['res.partner'].simple_vat_check('es', nif):
                valores['vat'] = tNif

            provincia = self.env['res.country.state'].sudo().search([('name', 'ilike', str(elemento[7]).strip())], limit=1)
            if provincia:
                valores['state_id'] = provincia.id

            tCliente = self.env['res.partner'].sudo().search([('codigo', '=', str(elemento[0]).strip())], limit=1)
            if tCliente:
                tCliente.write(valores)
            else:
                tCliente = self.env['res.partner'].sudo().create(valores)

            # Bancos
            sql = f"Select IBAN,CUENTAIBAN FROM banc_cli where CLIENTE='{str(elemento[0])}'"
            cuentas = self.env['sensovader.sincronizar'].consultar(sql, '2021KE')
            for cuenta in cuentas:
                tCuenta = ''
                if cuenta[0]:
                    tCuenta += str(cuenta[0])
                if cuenta[1]:
                    tCuenta += str(cuenta[1])
                if len(tCuenta) in [20, 24] and tCuenta != '00000000000000000000':
                    banco = self.env['res.partner.bank'].sudo().search([
                        ('partner_id', '=', tCliente.id),
                        ('acc_number', '=', tCuenta)
                    ], limit=1)
                    if not banco:
                        self.env['res.partner.bank'].sudo().create({'partner_id': tCliente.id, 'acc_number': tCuenta})

            # Direcciones
            sql = f"Select LINEA,NOMBRE,DIRECCION,CODPOS,POBLACION,PROVINCIA,TELEFONO,FAX from env_cli where CLIENTE='{str(elemento[0])}'"
            direcciones = self.env['sensovader.sincronizar'].consultar(sql, '2021KE')
            for direccion in direcciones:
                valores = {
                    'parent_id': tCliente.id,
                    'type': 'other',
                    'tipo': 'direccion',
                    'linea': str(direccion[0]).strip(),
                    'name': str(direccion[1]).strip(),
                    'street': str(direccion[2]).strip(),
                    'zip': str(direccion[3]).strip(),
                    'city': str(direccion[4]).strip(),
                    'phone': str(direccion[6]).strip(),
                    'fax': str(direccion[7]).strip(),
                    'country_id': 68,
                }
                provincia = self.env['res.country.state'].sudo().search([('name', 'ilike', str(direccion[5]).strip())], limit=1)
                if provincia:
                    valores['state_id'] = provincia.id
                tDireccion = self.env['res.partner'].sudo().search([
                    ('parent_id', '=', tCliente.id),
                    ('linea', '=', str(direccion[0]).strip()),
                    ('type', '=', 'other'),
                    ('tipo', '=', 'direccion'),
                ], limit=1)
                if tDireccion:
                    tDireccion.write(valores)
                else:
                    self.env['res.partner'].sudo().create(valores)

            # Contactos
            sql = f"Select LINEA,PERSONA,CARGO,EMAIL,TELEFONO from cont_cli where CLIENTE='{str(elemento[0])}'"
            contactos = self.env['sensovader.sincronizar'].consultar(sql, '2021KE')
            for c in contactos:
                valores = {
                    'parent_id': tCliente.id,
                    'type': 'contact',
                    'tipo': 'contacto',
                    'linea': str(c[0]).strip(),
                    'name': str(c[1]).strip(),
                    'function': str(c[2]).strip(),
                    'email': str(c[3]).strip(),
                    'phone': str(c[4]).strip(),
                }
                tContacto = self.env['res.partner'].sudo().search([
                    ('parent_id', '=', tCliente.id),
                    ('linea', '=', str(c[0]).strip()),
                    ('type', '=', 'contact'),
                    ('tipo', '=', 'contacto'),
                ], limit=1)
                if tContacto:
                    tContacto.write(valores)
                else:
                    self.env['res.partner'].sudo().create(valores)

            # Teléfonos
            sql = f"Select LINEA,TELEFONO,TEXTO from telf_cli where CLIENTE='{str(elemento[0])}'"
            telefonos = self.env['sensovader.sincronizar'].consultar(sql, '2021KE')
            for t in telefonos:
                valores = {
                    'parent_id': tCliente.id,
                    'type': 'contact',
                    'tipo': 'telefono',
                    'linea': str(t[0]).strip(),
                    'name': str(t[2]).strip(),
                    'phone': str(t[1]).strip(),
                }
                tTelefono = self.env['res.partner'].sudo().search([
                    ('parent_id', '=', tCliente.id),
                    ('linea', '=', str(t[0]).strip()),
                    ('type', '=', 'contact'),
                    ('tipo', '=', 'telefono'),
                ], limit=1)
                if tTelefono:
                    tTelefono.write(valores)
                else:
                    self.env['res.partner'].sudo().create(valores)

            self.env.cr.commit()

        # Importar Proveedores
        sql = "Select CODIGO,NOMBRE,NOMBRE2,DIRECCION,CODPOST,POBLACION,PROVINCIA,CIF,EMAIL,OBSERVACIO from proveed"
        lista = self.env['sensovader.sincronizar'].consultar(sql, '2021KE')
        for elemento in lista:
            valores = {
                'company_id': 1,
                'company_type': 'company',
                'codigo': str(elemento[0]).strip(),
                'name': str(elemento[1]).strip(),
                'comercial': str(elemento[2]).strip(),
                'street': str(elemento[3]).strip(),
                'zip': str(elemento[4]).strip(),
                'city': str(elemento[5]).strip(),
                'email': str(elemento[8]).strip(),
                'comment': str(elemento[9]).strip(),
                'country_id': 68,
            }
            cif = str(elemento[7]).strip() if elemento[7] else ''
            tNif = f"ES{cif}" if cif else None
            if cif and self.env['res.partner'].simple_vat_check('es', cif):
                valores['vat'] = tNif
            provincia = self.env['res.country.state'].sudo().search([('name', 'ilike', str(elemento[6]).strip())], limit=1)
            if provincia:
                valores['state_id'] = provincia.id

            tProveedor = self.env['res.partner'].sudo().search([('codigo', '=', str(elemento[0]).strip())], limit=1)
            if tProveedor:
                tProveedor.write(valores)
            else:
                tProveedor = self.env['res.partner'].sudo().create(valores)

            sql = f"Select IBAN,CUENTAIBAN FROM banc_pro where PROVEEDOR='{str(elemento[0])}'"
            cuentas = self.env['sensovader.sincronizar'].consultar(sql, '2021KE')
            for cuenta in cuentas:
                tCuenta = ''
                if cuenta[0]:
                    tCuenta += str(cuenta[0])
                if cuenta[1]:
                    tCuenta += str(cuenta[1])
                if len(tCuenta) in [20, 24] and tCuenta != '00000000000000000000':
                    banco = self.env['res.partner.bank'].sudo().search([
                        ('partner_id', '=', tProveedor.id),
                        ('acc_number', '=', tCuenta)
                    ], limit=1)
                    if not banco:
                        self.env['res.partner.bank'].sudo().create({'partner_id': tProveedor.id, 'acc_number': tCuenta})

            # Direcciones proveedor
            sql = f"Select LINEA,NOMBRE,DIRECCION,CODPOS,POBLACION,PROVINCIA,TELEFONO,FAX from env_pro where PROVEEDOR='{str(elemento[0])}'"
            direcciones = self.env['sensovader.sincronizar'].consultar(sql, '2021KE')
            for direccion in direcciones:
                valores = {
                    'parent_id': tProveedor.id,
                    'type': 'other',
                    'tipo': 'direccion',
                    'linea': str(direccion[0]).strip(),
                    'name': str(direccion[1]).strip(),
                    'street': str(direccion[2]).strip(),
                    'zip': str(direccion[3]).strip(),
                    'city': str(direccion[4]).strip(),
                    'phone': str(direccion[6]).strip(),
                    'fax': str(direccion[7]).strip(),
                    'country_id': 68,
                }
                provincia = self.env['res.country.state'].sudo().search([('name', 'ilike', str(direccion[5]).strip())], limit=1)
                if provincia:
                    valores['state_id'] = provincia.id
                tDireccion = self.env['res.partner'].sudo().search([
                    ('parent_id', '=', tProveedor.id),
                    ('linea', '=', str(direccion[0]).strip()),
                    ('type', '=', 'other'),
                    ('tipo', '=', 'direccion'),
                ], limit=1)
                if tDireccion:
                    tDireccion.write(valores)
                else:
                    self.env['res.partner'].sudo().create(valores)

            # Contactos proveedor
            sql = f"Select LINEA,PERSONA,CARGO,EMAIL,TELEFONO from cont_pro where PROVEEDOR='{str(elemento[0])}'"
            contactos = self.env['sensovader.sincronizar'].consultar(sql, '2021KE')
            for c in contactos:
                valores = {
                    'parent_id': tProveedor.id,
                    'type': 'contact',
                    'tipo': 'contacto',
                    'linea': str(c[0]).strip(),
                    'name': str(c[1]).strip(),
                    'function': str(c[2]).strip(),
                    'email': str(c[3]).strip(),
                    'phone': str(c[4]).strip(),
                }
                tContacto = self.env['res.partner'].sudo().search([
                    ('parent_id', '=', tProveedor.id),
                    ('linea', '=', str(c[0]).strip()),
                    ('type', '=', 'contact'),
                    ('tipo', '=', 'contacto'),
                ], limit=1)
                if tContacto:
                    tContacto.write(valores)
                else:
                    self.env['res.partner'].sudo().create(valores)

            # Teléfonos proveedor
            sql = f"Select LINEA,TELEFONO,TEXTO from telf_pro where PROVEEDOR='{str(elemento[0])}'"
            telefonos = self.env['sensovader.sincronizar'].consultar(sql, '2021KE')
            for t in telefonos:
                valores = {
                    'parent_id': tProveedor.id,
                    'type': 'contact',
                    'tipo': 'telefono',
                    'linea': str(t[0]).strip(),
                    'name': str(t[2]).strip(),
                    'phone': str(t[1]).strip(),
                }
                tTelefono = self.env['res.partner'].sudo().search([
                    ('parent_id', '=', tProveedor.id),
                    ('linea', '=', str(t[0]).strip()),
                    ('type', '=', 'contact'),
                    ('tipo', '=', 'telefono'),
                ], limit=1)
                if tTelefono:
                    tTelefono.write(valores)
                else:
                    self.env['res.partner'].sudo().create(valores)
