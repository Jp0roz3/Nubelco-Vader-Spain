
from odoo import fields, models


class AccountJournal(models.Model):
    _inherit = "account.journal"

    default_sheet_mapping_id = fields.Many2one(
        comodel_name="account.bank.statement.import.sheet.mapping",
        string="Default TXT/CSV/XLSX Mapping",
    )

    def _get_bank_statements_available_import_formats(self):
        res = super()._get_bank_statements_available_import_formats()
        if "TXT/CSV/XLSX" not in res:
            res.append("TXT/CSV/XLSX")
        return res
