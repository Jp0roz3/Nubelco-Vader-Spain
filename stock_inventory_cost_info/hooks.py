# Copyright 2019 Tecnativa
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).


def post_init_hook(env):
    '''Initialize stored values.

    Odoo 18 calls post-init hooks with an Environment.
    This hook keeps the original intent of setting historical adjustment cost to
    zero at install time.
    '''
    env.cr.execute("UPDATE stock_quant SET adjustment_cost = 0 WHERE adjustment_cost IS NULL")
