
==================================
Bank Statement TXT/CSV/XLSX Import
==================================

This module allows you to import any TXT/CSV or XLSX file in Odoo as bank statements.

Configuration
=============

To create TXT/CSV/XLSX statement sheet columns mapping:

#. Open *Invoicing > Configuration > Accounting > Statement Sheet Mappings*
#. Create mapping(s) according to your online banking software statement format

Usage
=====

#. Get statement in TXT/CSV or XLSX from your online banking software
#. Go to Odoo and import the statement file, selecting corresponding format

Changelog
=========

12.0.2.0.0
~~~~~~~~~~

* [BREAKING] New mapping, please review mappings after upgrade.
* [BREAKING] Different bank accounts have to be used per each currency.
* [ADD] Support for both Statement and Activity reports.
* [ADD] Separate fee and currency exchange parsing.
