# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from . import models
from . import wizard
from . import hooks

# Odoo busca pre_init_hook en el namespace del módulo
pre_init_hook = hooks.pre_init_hook
