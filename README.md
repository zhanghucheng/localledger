# LocalLedger — Zero-Upload Offline Bank Statement PDF to CSV, Excel & QuickBooks (`.qbo`)

[![Live Zero-Upload Studio](https://img.shields.io/badge/Live_Converter-ledger.meloza.app-0f766e?style=for-the-badge)](https://ledger.meloza.app)
[![Airplane Mode Safe](https://img.shields.io/badge/Network_Traffic-0_KB_Uploaded_(Local_RAM)-0f172a?style=for-the-badge)](https://ledger.meloza.app/?sample=1#tool)
[![No Monthly Fees](https://img.shields.io/badge/License-Free_Sandbox_%2B_%2424_Lifetime_Pro-10b981?style=for-the-badge)](https://ledger.meloza.app/#pricing)

> **Convert bank statement PDFs into clean CSV, Multi-Sheet Excel (`.xls`), QuickBooks Web Connect (`.qbo`), and Xero feeds — without uploading sensitive financial statements to anyone's cloud.** Runs 100% locally in your browser using native `DecompressionStream('deflate')` with automatic row-by-row **`$0.00` running-balance reconciliation**.

👉 **Test Live With 1-Click Sample Chase Business PDF (Zero Login):** **[https://ledger.meloza.app](https://ledger.meloza.app/?sample=1#tool)**

![LocalLedger Zero-Upload PDF to CSV/QBO Demo](./assets/demo.gif)

---

## Why Bookkeepers, CPAs & Founders Use LocalLedger

- **100% Client-Side Privacy (`0 KB` Uploaded):** Disconnect Wi-Fi or watch Chrome DevTools → `Network` stay at `0 requests` while parsing multi-page client bank statements.
- **Automatic `$0.00` Running-Balance Audit:** Checks `Previous Balance - Debit + Credit == Ending Balance` across every extracted row and flags even a `$0.01` discrepancy before you import into QuickBooks or Xero.
- **Direct Accounting Exports:**
  - Clean normalized **CSV** (Free 10-row sandbox unlocked with zero signup)
  - **Multi-Sheet Excel (`.xls`)** with automatic Category Cash Flow Summary tab
  - **QuickBooks Online & Desktop Web Connect (`.qbo`)** with deterministic `FITID` deduplication
  - **Xero Bank Feed CSV** (`*Date`, `*Amount`, `Payee`, `Description`, `Reference`)
- **No `$49/mo` SaaS Subscriptions or `"$1.99 Trial"` Traps:** Pay `$24` once via Creem and keep the standalone single-file Offline Desktop HTML5 App (`LocalLedger-Pro-Offline.html`) forever.

---

## Free Open-Source CLI Utility: `reconcile_csv_audit.mjs`

Audit any exported bank CSV from your terminal (Node.js 18+ or Bun, zero dependencies) to detect missing page-break rows or `$0.01` balance drift before importing into QuickBooks:

```bash
node examples/reconcile_csv_audit.mjs ./statement.csv
```

---

## Comparisons & Accounting Guides
- [DocuClipper Alternative ($24 Once vs $39–$79/mo Cloud Quotas)](https://ledger.meloza.app/docuclipper-alternative.html)
- [BankStatementConverter.com Alternative (Zero Cloud Upload)](https://ledger.meloza.app/bankstatementconverter-alternative.html)
- [Dext & AutoEntry Alternative for Historical Catch-Up Bookkeeping](https://ledger.meloza.app/dext-autoentry-alternative-local.html)
- [How to Convert Bank Statement PDF to QuickBooks (`.QBO`) Offline](https://ledger.meloza.app/convert-bank-statement-pdf-to-qbo-quickbooks-offline.html)
- [Convert Chase, BofA, Wells Fargo & Mercury PDFs to Excel Locally](https://ledger.meloza.app/chase-wells-fargo-bofa-pdf-to-excel-local.html)
- [Avoid "$1.99 Trial → $49.99/mo" PDF Converter Traps](https://ledger.meloza.app/no-subscription-bank-statement-pdf-to-csv.html)

## Sister Zero-Subscription Tools by Meloza
- **[MarginKit](https://marginkit.meloza.app)** — Global payment processor fee & AI SaaS profit margin calculators.
- **[RatioPack](https://ratios.meloza.app)** — 1-click Etsy printable wall art 5-ratio & verified 300 DPI ZIP packer.
- **[MCPKit](https://mcpkit.meloza.app)** — Visual Model Context Protocol (MCP) & AI coding rules generators.
