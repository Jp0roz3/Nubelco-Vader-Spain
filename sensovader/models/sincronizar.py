# -*- coding: utf-8 -*-
import datetime
import logging

from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

try:
    import pyodbc
except Exception:  # pragma: no cover
    pyodbc = None


class SensovaderSincronizar(models.Model):
    _name = 'sensovader.sincronizar'
    _description = 'Sincronización de objetos con SQL Server'
    _rec_name = 'res_model'

    res_model = fields.Char()
    fecha_actualizacion = fields.Datetime()
    numero_registros = fields.Integer()

    def sincronizar(self):
        for rec in self:
            if rec.res_model and rec.res_model in rec.env:
                model = rec.env[rec.res_model].sudo()
                method = getattr(model, 'sincronizar_anterior', None)
                if callable(method):
                    method()
                    numero = model.search_count([])
                    rec.write({
                        'numero_registros': numero,
                        'fecha_actualizacion': fields.Datetime.now(),
                    })

    # --- SQL Server connection helpers ---
    def _get_sqlserver_params(self, database=None):
        ICP = self.env['ir.config_parameter'].sudo()
        host = ICP.get_param('sensovader.sqlserver.host', '')
        user = ICP.get_param('sensovader.sqlserver.user', '')
        password = ICP.get_param('sensovader.sqlserver.password', '')
        db = database or ICP.get_param('sensovader.sqlserver.database', '')
        driver = ICP.get_param('sensovader.sqlserver.driver', 'ODBC Driver 17 for SQL Server')
        if not (host and user and password and db):
            raise UserError(_(
                'Faltan parámetros de SQL Server. Configure: host, user, password y database en Ajustes Técnicos '
                '(ir.config_parameter) con prefijos sensovader.sqlserver.*'
            ))
        return driver, host, db, user, password

    def consultar(self, consulta, database=None):
        """Ejecuta una consulta y devuelve una lista de filas (tuplas)."""
        if pyodbc is None:
            raise UserError(_('La librería pyodbc no está instalada en el entorno Python.'))
        driver, host, db, user, password = self._get_sqlserver_params(database=database)
        conn_str = f'DRIVER={{{driver}}};SERVER={host};DATABASE={db};UID={user};PWD={password}'
        conn = None
        cursor = None
        try:
            conn = pyodbc.connect(conn_str)
            cursor = conn.cursor()
            cursor.execute(consulta)
            return cursor.fetchall()
        finally:
            try:
                if cursor:
                    cursor.close()
            except Exception:
                pass
            try:
                if conn:
                    conn.close()
            except Exception:
                pass

    def sincronizarTodos(self, actualizar=False):
        # Mantiene el comportamiento; requiere que exista el modelo sensovader.sincronizar_objeto.
        admin_user = self.env['res.users'].sudo().browse(2)
        admin_user.message_post(body=f"Iniciando sincronización SQL Server: {datetime.datetime.now()}")
        for obj in self.env['sensovader.sincronizar_objeto'].sudo().search([]):
            obj.sincronizar(actualizar)
        admin_user.message_post(body=f"Finalizada sincronización SQL Server: {datetime.datetime.now()}")

    def prueba(self):
        sql = 'Select count(*) as n from fpag'
        for r in self.consultar(sql, '2021KE'):
            _logger.info('Res: %s', r[0])
