
import itertools
import logging
from datetime import datetime
from decimal import Decimal
from io import StringIO

from odoo import _, api, models

_logger = logging.getLogger(__name__)

try:
    from csv import reader
    import xlrd
    from xlrd.xldate import xldate_as_datetime
except Exception as err:  # pragma: no cover
    _logger.error(err)

try:
    from openpyxl import load_workbook
except Exception:  # pragma: no cover
    load_workbook = None


class AccountBankStatementImportSheetParser(models.TransientModel):
    _name = "account.bank.statement.import.sheet.parser"
    _description = "Account Bank Statement Import Sheet Parser"

    @api.model
    def parse_header(self, data_file, encoding, csv_options):
        if load_workbook is not None:
            try:
                wb = load_workbook(filename=None, data=data_file, read_only=True)
                ws = wb.worksheets[0]
                return [str(c.value or "").strip() for c in next(ws.iter_rows(min_row=1, max_row=1))]
            except Exception:
                pass
        try:
            workbook = xlrd.open_workbook(file_contents=data_file, encoding_override=encoding or None)
            sheet = workbook.sheet_by_index(0)
            return [str(v) for v in sheet.row_values(0)]
        except Exception:
            pass
        data = StringIO(data_file.decode(encoding or "utf-8"))
        csv_data = reader(data, **(csv_options or {}))
        return list(next(csv_data))

    @api.model
    def parse(self, data_file, mapping):
        journal = self.env["account.journal"].browse(self.env.context.get("journal_id"))
        currency_code = (journal.currency_id or journal.company_id.currency_id).name
        account_number = getattr(journal.bank_account_id, "acc_number", False) or False

        lines = self._parse_lines(mapping, data_file, currency_code)
        if not lines:
            return currency_code, account_number, [{"transactions": []}]

        lines = list(sorted(lines, key=lambda l: l["timestamp"]))
        first_line, last_line = lines[0], lines[-1]
        data = {"date": first_line["timestamp"].date()}
        if mapping.balance_column:
            balance_start = first_line["balance"] - first_line["amount"]
            data["balance_start"] = float(balance_start)
            data["balance_end_real"] = float(last_line["balance"])

        transactions = list(itertools.chain.from_iterable(self._convert_line_to_transactions(l) for l in lines))
        data["transactions"] = transactions
        return currency_code, account_number, [data]

    def _parse_lines(self, mapping, data_file, currency_code):
        # XLSX
        if load_workbook is not None:
            try:
                wb = load_workbook(filename=None, data=data_file, read_only=True, data_only=True)
                ws = wb.worksheets[0]
                header = [str(c.value or "").strip() for c in next(ws.iter_rows(min_row=1, max_row=1))]
                idx = self._columns_index(mapping, header)
                lines = []
                for row in ws.iter_rows(min_row=2, values_only=True):
                    line = self._line_from_values(mapping, currency_code, list(row or []), idx)
                    if line:
                        lines.append(line)
                return lines
            except Exception:
                pass

        # XLS
        try:
            workbook = xlrd.open_workbook(file_contents=data_file, encoding_override=mapping.file_encoding or None)
            sheet = workbook.sheet_by_index(0)
            header = [str(v) for v in sheet.row_values(0)]
            idx = self._columns_index(mapping, header)
            lines = []
            for r in range(1, sheet.nrows):
                values = []
                for c in range(sheet.row_len(r)):
                    cell_type = sheet.cell_type(r, c)
                    cell_value = sheet.cell_value(r, c)
                    if cell_type == xlrd.XL_CELL_DATE:
                        cell_value = xldate_as_datetime(cell_value, workbook.datemode)
                    values.append(cell_value)
                line = self._line_from_values(mapping, currency_code, values, idx)
                if line:
                    lines.append(line)
            return lines
        except Exception:
            pass

        # CSV
        csv_options = {}
        delim = mapping._get_column_delimiter_character()
        if delim:
            csv_options["delimiter"] = delim
        if mapping.quotechar:
            csv_options["quotechar"] = mapping.quotechar
        csv_reader = reader(StringIO(data_file.decode(mapping.file_encoding or "utf-8")), **csv_options)
        header = [v.strip() for v in next(csv_reader)]
        idx = self._columns_index(mapping, header)
        lines = []
        for row in csv_reader:
            line = self._line_from_values(mapping, currency_code, list(row), idx)
            if line:
                lines.append(line)
        return lines

    def _columns_index(self, mapping, header):
        get = header.index
        return {
            "timestamp": get(mapping.timestamp_column),
            "currency": get(mapping.currency_column) if mapping.currency_column else None,
            "amount": get(mapping.amount_column),
            "balance": get(mapping.balance_column) if mapping.balance_column else None,
            "orig_currency": get(mapping.original_currency_column) if mapping.original_currency_column else None,
            "orig_amount": get(mapping.original_amount_column) if mapping.original_amount_column else None,
            "dc": get(mapping.debit_credit_column) if mapping.debit_credit_column else None,
            "txid": get(mapping.transaction_id_column) if mapping.transaction_id_column else None,
            "desc": get(mapping.description_column) if mapping.description_column else None,
            "notes": get(mapping.notes_column) if mapping.notes_column else None,
            "ref": get(mapping.reference_column) if mapping.reference_column else None,
            "partner": get(mapping.partner_name_column) if mapping.partner_name_column else None,
            "bank": get(mapping.bank_name_column) if mapping.bank_name_column else None,
            "acct": get(mapping.bank_account_column) if mapping.bank_account_column else None,
        }

    def _line_from_values(self, mapping, currency_code, values, idx):
        ts = values[idx["timestamp"]]
        curr = values[idx["currency"]] if idx["currency"] is not None else currency_code
        amt = values[idx["amount"]]
        bal = values[idx["balance"]] if idx["balance"] is not None else None
        oc = values[idx["orig_currency"]] if idx["orig_currency"] is not None else None
        oa = values[idx["orig_amount"]] if idx["orig_amount"] is not None else None
        dc = values[idx["dc"]] if idx["dc"] is not None else None
        txid = values[idx["txid"]] if idx["txid"] is not None else None
        desc = values[idx["desc"]] if idx["desc"] is not None else None
        notes = values[idx["notes"]] if idx["notes"] is not None else None
        ref = values[idx["ref"]] if idx["ref"] is not None else None
        partner = values[idx["partner"]] if idx["partner"] is not None else None
        bank = values[idx["bank"]] if idx["bank"] is not None else None
        acct = values[idx["acct"]] if idx["acct"] is not None else None

        # if currency column used, keep only journal currency
        if idx["currency"] is not None and curr != currency_code:
            return None

        if isinstance(ts, str):
            ts = datetime.strptime(ts, mapping.timestamp_format)

        amt = self._parse_decimal(amt, mapping)
        if bal not in (None, ""):
            bal = self._parse_decimal(bal, mapping)
        else:
            bal = None

        if dc:
            amt = amt.copy_abs()
            if dc == mapping.debit_value:
                amt = -amt

        if not oc:
            oc = curr
            oa = amt
        elif oc == curr:
            oa = amt

        if oa not in (None, ""):
            oa = self._parse_decimal(oa, mapping).copy_sign(amt)
        else:
            oa = 0.0

        line = {
            "timestamp": ts,
            "amount": amt,
            "currency": curr,
            "original_currency": oc,
            "original_amount": oa,
        }
        if bal is not None:
            line["balance"] = bal
        if txid not in (None, ""):
            line["transaction_id"] = txid
        if desc not in (None, ""):
            line["description"] = desc
        if notes not in (None, ""):
            line["notes"] = notes
        if ref not in (None, ""):
            line["reference"] = ref
        if partner not in (None, ""):
            line["partner_name"] = partner
        if bank not in (None, ""):
            line["bank_name"] = bank
        if acct not in (None, ""):
            line["bank_account"] = acct
        return line

    def _convert_line_to_transactions(self, line):
        tx = {
            "date": line["timestamp"],
            "amount": str(line["amount"]),
            "name": line.get("description") or _("N/A"),
        }

        # Original currency support
        if line["currency"] != line["original_currency"]:
            cur = self.env["res.currency"].search([("name", "=", line["original_currency"])], limit=1)
            if cur:
                tx.update({"amount_currency": str(line["original_amount"]), "currency_id": cur.id})

        # Unique ID
        txid = line.get("transaction_id")
        if txid:
            tx["unique_import_id"] = f"{txid}-{int(line['timestamp'].timestamp())}"

        # Reference
        if line.get("reference"):
            tx["ref"] = line["reference"]

        # Notes
        note = ""
        if line.get("bank_name"):
            note += _("Bank: %s; ") % (line["bank_name"],)
        if line.get("bank_account"):
            note += _("Account: %s; ") % (line["bank_account"],)
        if txid:
            note += _("Transaction ID: %s; ") % (txid,)

        if note and line.get("notes"):
            note = f"{note}
{str(line['notes']).strip()}"
        elif note:
            note = note.strip()
        if note:
            tx["note"] = note

        # Partner name & account number
        if line.get("partner_name"):
            tx["partner_name"] = line["partner_name"]
        if line.get("bank_account"):
            tx["account_number"] = line["bank_account"]

        return [tx]

    def _parse_decimal(self, value, mapping):
        if isinstance(value, Decimal):
            return value
        if isinstance(value, float):
            return Decimal(value)
        thousands, decimal = mapping._get_float_separators()
        s = str(value)
        s = s.replace(thousands, "")
        s = s.replace(decimal, ".")
        return Decimal(s)
