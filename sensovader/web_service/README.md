# web_service (AYCO) — Odoo v18

Este paquete contiene **todas las carpetas** de `web_service/`:

- `ayco_client.py`: cliente REST + SOAP con **kill-switch** (`sensovader.ayco_enabled`).
- `templates/`: QWeb de **SOAP** (`xml_machine`, `xml_articulos`, `xml_error_template`).
- `service_views/`: QWeb de **históricos** y **respuestas** (`machine_history.xml`, `set_materiales_servicio.xml`, `set_parte_horas.xml`, `ayco_settings.xml`).
- `models/`: `ayco_sync.py` (refactor) con llamadas seguras y sincronía a parámetros.
- `data/`: `ayco_api_settings.xml` (singleton **sin** credenciales) y `ayco_cron.xml` (**inactivo** por defecto).
- `controllers/`: `main_controller.py` con rutas SOAP y **guardias** (`ayco_enabled` + `ayco_expose_endpoints`).

## Parámetros necesarios
- `sensovader.ayco_enabled` → **False** en TEST (apagado total).
- `sensovader.ayco_expose_endpoints` → **False** en TEST (no exponer endpoints SOAP).
- `sensovader.ayco_rest_base_url`, `sensovader.ayco_rest_api_key`, `sensovader.ayco_soap_wsdl_url`.

## Notas
- Los endpoints REST (`/servicio`, `/instalacion`, `/obra`) incluyen cabecera `X-API-KEY`.
- Las operaciones SOAP usan `Service.asmx` y `SOAPAction: http://vadersl.es/{operacion}`.
- En TEST, con `ayco_enabled=False`, **no** se realizan llamadas; los crons están **inactivos** y los endpoints pueden devolver Fault/403 si `ayco_expose_endpoints=False`.
