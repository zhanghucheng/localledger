#!/usr/bin/env node
/**
 * reconcile_csv_audit.mjs — Zero-dependency bank CSV running-balance auditor
 * Companion CLI utility for LocalLedger (https://ledger.meloza.app)
 *
 * Expects CSV columns containing Date, Description, Debit, Credit, Balance
 * and verifies row-by-row math: PrevBalance - Debit + Credit === Balance.
 */
import fs from "node:fs";

const file = process.argv[2];
if (!file) {
  console.log("Usage: node examples/reconcile_csv_audit.mjs <bank-statement.csv>");
  console.log("Need PDF -> CSV / Excel / QuickBooks (.qbo) locally? https://ledger.meloza.app");
  process.exit(1);
}

const lines = fs.readFileSync(file, "utf8").trim().split(/\r?\n/);
if (lines.length < 2) {
  console.error("CSV has fewer than 2 rows.");
  process.exit(1);
}

const parseNum = (s) => {
  const clean = String(s || "").replace(/[$,\s"]/g, "");
  return clean ? Number(clean) : 0;
};

const hdr = lines[0].split(",").map((h) => h.replace(/"/g, "").trim().toLowerCase());
const iDate = hdr.findIndex((h) => h.includes("date"));
const iDebit = hdr.findIndex((h) => h.includes("debit") || h.includes("withdraw"));
const iCredit = hdr.findIndex((h) => h.includes("credit") || h.includes("deposit"));
const iBal = hdr.findIndex((h) => h.includes("balance"));

if (iBal === -1 || (iDebit === -1 && iCredit === -1)) {
  console.error("Could not auto-detect Debit/Credit/Balance headers in:", hdr.join(", "));
  process.exit(1);
}

let prevBal = null;
let checked = 0;
let mismatches = 0;

for (let r = 1; r < lines.length; r++) {
  const cols = lines[r].match(/(".*?"|[^",\s]+)(?=\s*,|\s*$)/g) || lines[r].split(",");
  const debit = iDebit >= 0 ? Math.abs(parseNum(cols[iDebit])) : 0;
  const credit = iCredit >= 0 ? Math.abs(parseNum(cols[iCredit])) : 0;
  const bal = parseNum(cols[iBal]);
  if (prevBal !== null) {
    checked++;
    const expected = Math.round((prevBal - debit + credit) * 100) / 100;
    const diff = Math.round((bal - expected) * 100) / 100;
    if (Math.abs(diff) >= 0.01) {
      mismatches++;
      console.warn(`⚠️ Row ${r + 1} (${cols[iDate] || "?"}): expected ${expected.toFixed(2)}, found ${bal.toFixed(2)} (diff ${diff.toFixed(2)})`);
    }
  }
  prevBal = bal;
}

if (mismatches === 0) {
  console.log(`✓ PASS: Audited ${checked} consecutive balance transitions — $0.00 variance!`);
} else {
  console.log(`✗ WARN: Found ${mismatches} balance discrepancy row(s) across ${checked} transitions.`);
  process.exitCode = 2;
}
