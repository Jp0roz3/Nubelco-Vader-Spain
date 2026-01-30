# -*- coding: utf-8 -*-
import logging
from datetime import datetime
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import base64

import odoo
from odoo import http
from odoo.http import request, content_disposition

# Reutilizamos el Home del módulo web para sobreescribir algunas rutas.
import odoo.addons.web.controllers.main as main

_logger = logging.getLogger(__name__)


def _parse_id_list(value):
    """Parsea listas que llegan como string: "[1,2]" o "1,2" y devuelve lista de int."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        # ya vienen como lista
        return [int(v) for v in value if str(v).strip().isdigit()]
    s = str(value).strip()
    if not s:
        return []
    # quitar corchetes
    if s[0] == '[' and s[-1] == ']':
        s = s[1:-1]
    parts = [p.strip() for p in s.split(',') if p.strip()]
    ids = []
    for p in parts:
        # aceptar solo enteros
        if p.isdigit():
            ids.append(int(p))
    return ids


class Home(main.Home):

    @http.route(['/my', '/my/home'], type='http', auth='user', website=True)
    def home(self, **kwargs):
        # En tu módulo original rediriges al menú interno
        return request.redirect('/app')

    @http.route('/app', type='http', auth='user', website=True)
    def portada(self, **kwargs):
        return request.redirect('/web')

    @http.route('/web/login', type='http', auth='none', sitemap=False)
    def web_login(self, redirect=None, **kw):
        """Override del login para renderizar plantilla propia y mensajes."""
        main.ensure_db()
        request.params['login_success'] = False

        if request.httprequest.method == 'GET' and redirect and request.session.uid:
            return http.redirect_with_hash(redirect)

        if not request.uid:
            request.uid = odoo.SUPERUSER_ID

        values = request.params.copy()
        try:
            values['databases'] = http.db_list()
        except odoo.exceptions.AccessDenied:
            values['databases'] = None

        if request.httprequest.method == 'POST':
            old_uid = request.uid
            try:
                uid = request.session.authenticate(
                    request.session.db,
                    request.params.get('login'),
                    request.params.get('password'),
                )
                request.params['login_success'] = True
                return http.redirect_with_hash(self._login_redirect(uid, redirect=redirect))
            except odoo.exceptions.AccessDenied as e:
                request.uid = old_uid
                if e.args == odoo.exceptions.AccessDenied().args:
                    values['error'] = 'Usuario / Contraseña incorrecta'
                else:
                    values['error'] = e.args[0]
        else:
            if request.params.get('error') == 'access':
                values['error'] = _('Only employee can access this database. Please contact the administrator.')

        if 'login' not in values and request.session.get('auth_login'):
            values['login'] = request.session.get('auth_login')

        if not odoo.tools.config['list_db']:
            values['disable_database_manager'] = True

        if 'login' not in values and 'login' in request.params:
            values['login'] = request.params.get('login')

        response = request.render('sensovader.login', values)
        response.headers['X-Frame-Options'] = 'DENY'
        return response

    @http.route('/web/invoice/download_attachments', type='http', auth='user', website=True)
    def invoice_download_attachments(self, invoice_ids=None, **kw):
        """Genera un ZIP con adjuntos de facturas.

        Espera invoice_ids en formato "[1,2,3]" o "1,2,3".
        Solo incluye adjuntos de account.move a los que el usuario tenga acceso.
        """
        ids = _parse_id_list(invoice_ids)
        if not ids:
            return request.not_found()

        # Validar acceso a facturas (reglas + ACL)
        moves = request.env['account.move'].browse(ids).exists()
        # check_access_rule puede lanzar AccessError
        moves.check_access_rights('read')
        moves.check_access_rule('read')

        # Buscar adjuntos asociados a esas facturas
        attachments = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'account.move'),
            ('res_id', 'in', moves.ids),
        ])

        # Construir ZIP en memoria
        zip_buffer = BytesIO()
        with ZipFile(zip_buffer, 'w', ZIP_DEFLATED) as zip_file:
            for att in attachments:
                try:
                    filename = att.name or f'attachment_{att.id}'
                    # Obtener binario
                    data = b''
                    if att.store_fname:
                        # Leer desde filestore
                        try:
                            data = att._file_read(att.store_fname)
                        except Exception:
                            # fallback a ruta completa (según implementación)
                            try:
                                full_path = att._full_path(att.store_fname)
                                with open(full_path, 'rb') as f:
                                    data = f.read()
                            except Exception:
                                _logger.exception('No se pudo leer archivo de adjunto %s', att.id)
                                continue
                    elif att.datas:
                        data = base64.b64decode(att.datas)
                    else:
                        continue

                    # Evitar colisiones de nombre
                    safe_name = filename
                    # Si ya existe, agrega id
                    if safe_name in zip_file.namelist():
                        safe_name = f"{att.id}_{filename}"

                    zip_file.writestr(safe_name, data)
                except Exception:
                    _logger.exception('Error agregando adjunto %s al zip', att.id)

        zip_filename = f"adjuntos_facturas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
        zip_content = zip_buffer.getvalue()

        return request.make_response(
            zip_content,
            headers=[
                ('Content-Type', 'application/zip'),
                ('Content-Disposition', content_disposition(zip_filename)),
            ],
        )
