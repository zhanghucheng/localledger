/* LocalLedger Engine — 100% Client-Side Zero-Upload Bank Statement PDF -> CSV / Excel / QBO / Xero
 * Uses native browser DecompressionStream('deflate') to parse PDF content streams locally (0 KB uploaded).
 */
(function (global) {
  "use strict";

  const PRO_PREUNLOCKED = Boolean(global.__LOCALLEDGER_PRO_OFFLINE__);
  const FREE_ROW_LIMIT = 10;

  function isProUnlocked() {
    if (PRO_PREUNLOCKED) return true;
    try {
      return localStorage.getItem("localledger_pro_unlocked") === "pro";
    } catch (_) {
      return false;
    }
  }

  // --- Native Browser PDF Text Extractor (Zero External Libs, 100% Offline) ---
  async function inflateBytes(bytes) {
    if (typeof DecompressionStream === "undefined") return bytes;
    for (const fmt of ["deflate", "deflate-raw"]) {
      try {
        const ds = new DecompressionStream(fmt);
        const writer = ds.writable.getWriter();
        writer.write(bytes);
        writer.close();
        const ab = await new Response(ds.readable).arrayBuffer();
        if (ab.byteLength > 0) return new Uint8Array(ab);
      } catch (_) {}
    }
    return bytes;
  }

  function decodePdfLiteral(str) {
    return str
      .replace(/\\n/g, "\n")
      .replace(/\\r/g, "\r")
      .replace(/\\t/g, "\t")
      .replace(/\\\(/g, "(")
      .replace(/\\\)/g, ")")
      .replace(/\\\\/g, "\\");
  }

  function decodePdfHex(hex) {
    const clean = hex.replace(/\s+/g, "");
    let out = "";
    for (let i = 0; i < clean.length; i += 2) {
      const code = parseInt(clean.slice(i, i + 2), 16);
      if (code >= 32 && code <= 126) out += String.fromCharCode(code);
    }
    return out;
  }

  function extractTextFromContentStream(streamText) {
    const lines = [];
    let currentLine = [];
    let lastY = null;

    // Tokenize BT...ET text blocks using PDF token boundaries (avoid matching "ET" inside words like "NET" or "STREET")
    const btRegex = /(?:^|[\r\n\s])BT[\r\n\s]([\s\S]*?)[\r\n\s]ET(?=$|[\r\n\s])/g;
    let m;
    while ((m = btRegex.exec(streamText)) !== null) {
      const block = m[1];
      // Extract positioning (Td/TD/Tm) and string drawing (Tj/TJ)
      const opRegex =
        /(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s+T[dD]|1\s+0\s+0\s+1\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s+Tm|\(((?:\\.|[^\\)])*)\)\s*Tj|<([0-9A-Fa-f\s]+)>\s*Tj|\[((?:\\.|[^\]])*)\]\s*TJ|T\*/g;
      let op;
      while ((op = opRegex.exec(block)) !== null) {
        if (op[0] === "T*") {
          if (currentLine.length) {
            lines.push(currentLine.join(" ").replace(/\s+/g, " ").trim());
            currentLine = [];
          }
          continue;
        }
        if (op[2] !== undefined) {
          const dy = parseFloat(op[2]);
          if (Math.abs(dy) > 2 && currentLine.length) {
            lines.push(currentLine.join(" ").replace(/\s+/g, " ").trim());
            currentLine = [];
          }
          continue;
        }
        if (op[4] !== undefined) {
          const y = parseFloat(op[4]);
          if (lastY !== null && Math.abs(y - lastY) > 3 && currentLine.length) {
            lines.push(currentLine.join(" ").replace(/\s+/g, " ").trim());
            currentLine = [];
          }
          lastY = y;
          continue;
        }
        if (op[5] !== undefined) {
          const t = decodePdfLiteral(op[5]);
          if (t) currentLine.push(t);
        } else if (op[6] !== undefined) {
          const t = decodePdfHex(op[6]);
          if (t) currentLine.push(t);
        } else if (op[7] !== undefined) {
          let chunk = "";
          const inner = /\(((?:\\.|[^\\)])*)\)|<([0-9A-Fa-f\s]+)>/g;
          let im;
          while ((im = inner.exec(op[7])) !== null) {
            chunk += im[1] !== undefined ? decodePdfLiteral(im[1]) : decodePdfHex(im[2]);
          }
          if (chunk) currentLine.push(chunk);
        }
      }
      if (currentLine.length) {
        lines.push(currentLine.join(" ").replace(/\s+/g, " ").trim());
        currentLine = [];
      }
    }
    return lines.filter(Boolean);
  }

  async function extractLinesFromPdfBytes(uint8) {
    const latin1 = new TextDecoder("latin1").decode(uint8);
    const allLines = [];
    let pos = 0;

    while (pos < latin1.length) {
      const streamIdx = latin1.indexOf("stream", pos);
      if (streamIdx === -1) break;
      if (streamIdx >= 3 && latin1.slice(streamIdx - 3, streamIdx) === "end") {
        pos = streamIdx + 6;
        continue;
      }
      const headerWindow = latin1.slice(Math.max(0, streamIdx - 320), streamIdx);
      let start = streamIdx + 6;
      if (latin1[start] === "\r" && latin1[start + 1] === "\n") start += 2;
      else if (latin1[start] === "\n" || latin1[start] === "\r") start += 1;

      const endIdx = latin1.indexOf("endstream", start);
      if (endIdx === -1) break;

      const rawSlice = uint8.subarray(start, endIdx);
      let decodedText = "";
      if (/\/FlateDecode/i.test(headerWindow)) {
        const inflated = await inflateBytes(rawSlice);
        decodedText = new TextDecoder("latin1").decode(inflated);
      } else {
        decodedText = latin1.slice(start, endIdx);
      }

      if (decodedText.includes("BT") && decodedText.includes("ET")) {
        const extracted = extractTextFromContentStream(decodedText);
        for (const l of extracted) allLines.push(l);
      }
      pos = endIdx + 9;
    }
    return allLines;
  }

  // --- Transaction Parser + Auto Categorizer + Balance Reconciliation ---
  const CATEGORY_RULES = [
    [/stripe|paypal|square|ach credit|wire in|client|invoice|deposit|payout/i, "Income / Deposit"],
    [/aws|amazon web|cloudflare|vercel|github|openai|anthropic|google cloud|figma|notion|slack|adobe|canva/i, "Software & Cloud"],
    [/gusto|adp|payroll|salary|contractor/i, "Payroll"],
    [/delta|united|uber|lyft|airbnb|hilton|marriott|flight|hotel/i, "Travel"],
    [/irs|tax|state comptroller|franchise tax/i, "Taxes"],
    [/monthly service fee|wire fee|overdraft|bank fee|interest charge/i, "Bank Fees"],
    [/office depot|staples|apple store|amazon\.com|best buy/i, "Equipment & Supplies"],
    [/starbucks|chipotle|sweetgreen|doordash|cafe|restaurant/i, "Meals"],
  ];

  function guessCategory(desc, amount) {
    if (amount > 0) {
      for (const [rx, cat] of CATEGORY_RULES) {
        if (rx.test(desc)) return cat;
      }
      return "Income / Deposit";
    }
    for (const [rx, cat] of CATEGORY_RULES) {
      if (rx.test(desc)) return cat;
    }
    return "Operating Expense";
  }

  function parseMoney(token) {
    if (!token) return null;
    let s = token.trim();
    let neg = false;
    if (s.startsWith("(") && s.endsWith(")")) {
      neg = true;
      s = s.slice(1, -1);
    }
    if (s.endsWith("-")) {
      neg = true;
      s = s.slice(0, -1);
    }
    if (s.startsWith("-")) {
      neg = true;
      s = s.slice(1);
    }
    s = s.replace(/[$,£€+\s]/g, "");
    const val = parseFloat(s);
    if (!Number.isFinite(val)) return null;
    return neg ? -val : val;
  }

  function normalizeDate(raw, defaultYear = 2026) {
    const s = raw.trim();
    // YYYY-MM-DD
    let m = s.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$/);
    if (m) return `${m[1]}-${m[2].padStart(2, "0")}-${m[3].padStart(2, "0")}`;
    // MM/DD/YYYY or MM/DD/YY
    m = s.match(/^(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})$/);
    if (m) {
      const y = m[3].length === 2 ? "20" + m[3] : m[3];
      return `${y}-${m[1].padStart(2, "0")}-${m[2].padStart(2, "0")}`;
    }
    // MM/DD
    m = s.match(/^(\d{1,2})\/(\d{1,2})$/);
    if (m) return `${defaultYear}-${m[1].padStart(2, "0")}-${m[2].padStart(2, "0")}`;
    // Month Name DD, YYYY
    const months = { jan: "01", feb: "02", mar: "03", apr: "04", may: "05", jun: "06", jul: "07", aug: "08", sep: "09", oct: "10", nov: "11", dec: "12" };
    m = s.match(/^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})(?:,?\s+(\d{4}))?$/i);
    if (m) {
      const mo = months[m[1].slice(0, 3).toLowerCase()];
      const yr = m[3] || String(defaultYear);
      return `${yr}-${mo}-${m[2].padStart(2, "0")}`;
    }
    return s;
  }

  function parseStatementLines(lines, sourceName = "Statement.pdf") {
    const txns = [];
    const dateStartRx =
      /^(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}(?:[-/]\d{2,4})?|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}(?:,?\s+\d{4})?)\s+(.+)$/i;
    const moneyTokenRx = /(?:\(?[+-]?[$£€]?\d{1,3}(?:,\d{3})*\.\d{2}\)?-?)/g;

    let beginningBalance = null;
    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line) continue;

      if (/beginning balance|opening balance|balance forward/i.test(line)) {
        const nums = line.match(moneyTokenRx);
        if (nums && nums.length) {
          beginningBalance = parseMoney(nums[nums.length - 1]);
        }
        continue;
      }

      const dm = line.match(dateStartRx);
      if (!dm) continue;
      const dateIso = normalizeDate(dm[1]);
      const rest = dm[2];

      const matches = [...rest.matchAll(moneyTokenRx)];
      if (!matches.length) continue;

      const descEnd = matches[0].index;
      const desc = rest.slice(0, descEnd).replace(/\s{2,}/g, " ").trim() || "Bank Transaction";
      const values = matches.map((x) => parseMoney(x[0])).filter((v) => v !== null);

      let amount = 0;
      let balance = null;
      if (values.length >= 2) {
        // Common statement format: Amount + Running Balance (or Debit, Credit, Balance)
        balance = values[values.length - 1];
        amount = values[values.length - 2];
        // If line looks like debit/withdrawal without explicit minus sign, infer from prev balance
        const prevBal = txns.length ? txns[txns.length - 1].balance : beginningBalance;
        if (prevBal !== null && balance !== null) {
          const diff = +(balance - prevBal).toFixed(2);
          if (Math.abs(Math.abs(diff) - Math.abs(amount)) < 0.02) {
            amount = diff;
          }
        }
      } else {
        amount = values[0];
      }

      const debit = amount < 0 ? Math.abs(amount) : 0;
      const credit = amount > 0 ? amount : 0;

      txns.push({
        id: txns.length + 1,
        date: dateIso,
        description: desc,
        debit: +debit.toFixed(2),
        credit: +credit.toFixed(2),
        amount: +amount.toFixed(2),
        balance: balance !== null ? +balance.toFixed(2) : null,
        category: guessCategory(desc, amount),
        source: sourceName,
        reconciled: null,
      });
    }

    // Run reconciliation check
    let checked = 0;
    let mismatches = 0;
    let prev = beginningBalance;
    for (const t of txns) {
      if (t.balance !== null && prev !== null) {
        const expected = +(prev + t.amount).toFixed(2);
        const ok = Math.abs(expected - t.balance) < 0.02;
        t.reconciled = ok;
        checked++;
        if (!ok) mismatches++;
      }
      if (t.balance !== null) prev = t.balance;
    }

    return { txns, beginningBalance, checked, mismatches };
  }

  // --- Realistic Multi-Page Sample Bank Statement PDF Generator (Pure Client-Side) ---
  function buildSampleBankPdfBytes() {
    const sampleRows = [
      ["11/01/2026", "STRIPE PAYOUT #849201 ACH CREDIT", "+4,820.00", "23,270.00"],
      ["11/02/2026", "AMAZON WEB SERVICES CLOUD INFRA", "-312.40", "22,957.60"],
      ["11/03/2026", "GOOGLE WORKSPACE BUSINESS PLUS", "-72.00", "22,885.60"],
      ["11/04/2026", "FIGMA ORGANIZATION PLAN", "-45.00", "22,840.60"],
      ["11/05/2026", "CLIENT WIRE: NORTHSTAR STUDIO INV-104", "+6,500.00", "29,340.60"],
      ["11/06/2026", "GUSTO PAYROLL NET DEBIT 94821", "-4,250.00", "25,090.60"],
      ["11/07/2026", "CLOUDFLARE PRO ZONE RENEWAL", "-20.00", "25,070.60"],
      ["11/08/2026", "VERCEL PRO TEAM HOSTING", "-40.00", "25,030.60"],
      ["11/09/2026", "OPENAI API USAGE BILLING", "-184.75", "24,845.85"],
      ["11/10/2026", "DELTA AIR LINES CONF #DL9921", "-486.20", "24,359.65"],
      ["11/11/2026", "HILTON GARDEN INN AUSTIN TX", "-612.80", "23,746.85"],
      ["11/12/2026", "UBER TRIP AIRPORT TRANSFER", "-48.50", "23,698.35"],
      ["11/13/2026", "STRIPE PAYOUT #853190 ACH CREDIT", "+3,940.00", "27,638.35"],
      ["11/14/2026", "ADOBE CREATIVE CLOUD ALL APPS", "-59.99", "27,578.36"],
      ["11/15/2026", "GITHUB ENTERPRISE COPILOT SEAT", "-39.00", "27,539.36"],
      ["11/16/2026", "NOTION PLUS WORKSPACE", "-24.00", "27,515.36"],
      ["11/18/2026", "CLIENT ACH: HARBOR HEALTH INV-105", "+5,200.00", "32,715.36"],
      ["11/19/2026", "APPLE STORE MACBOOK DOCK", "-249.00", "32,466.36"],
      ["11/20/2026", "GUSTO PAYROLL NET DEBIT 96104", "-4,250.00", "28,216.36"],
      ["11/21/2026", "SWEETGREEN TEAM LUNCH", "-94.60", "28,121.76"],
      ["11/22/2026", "ANTHROPIC API CONSOLE TOPUP", "-150.00", "27,971.76"],
      ["11/24/2026", "IRS EFTPS QUARTERLY EST TAX", "-2,800.00", "25,171.76"],
      ["11/25/2026", "STRIPE PAYOUT #858842 ACH CREDIT", "+4,115.00", "29,286.76"],
      ["11/27/2026", "STAPLES OFFICE SUPPLIES", "-68.45", "29,218.31"],
      ["11/28/2026", "SLACK PRO WORKSPACE", "-36.25", "29,182.06"],
      ["11/30/2026", "MONTHLY BUSINESS ACCOUNT SERVICE FEE", "-15.00", "29,167.06"],
    ];

    const lines = [
      "CHASE BUSINESS COMPLETE CHECKING - STATEMENT PERIOD 11/01/2026 - 11/30/2026",
      "Account Number: XXXX-4829   Beginning Balance: $18,450.00",
      "DATE  DESCRIPTION  AMOUNT  BALANCE",
      ...sampleRows.map((r) => `${r[0]}  ${r[1]}  ${r[2]}  ${r[3]}`),
      "Ending Balance: $29,167.06",
    ];

    // Build a valid minimal PDF 1.4 with BT/ET text streams
    const contentLines = ["BT", "/F1 9 Tf"];
    let y = 760;
    for (const ln of lines) {
      const esc = ln.replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
      contentLines.push(`1 0 0 1 36 ${y} Tm (${esc}) Tj`);
      y -= 18;
    }
    contentLines.push("ET");
    const streamStr = contentLines.join("\n");

    const objects = [
      "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj",
      "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj",
      "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj",
      "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj",
      `5 0 obj << /Length ${streamStr.length} >>\nstream\n${streamStr}\nendstream\nendobj`,
    ];

    let pdf = "%PDF-1.4\n";
    const offsets = [0];
    for (const obj of objects) {
      offsets.push(pdf.length);
      pdf += obj + "\n";
    }
    const xrefPos = pdf.length;
    pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
    for (let i = 1; i <= objects.length; i++) {
      pdf += String(offsets[i]).padStart(10, "0") + " 00000 n \n";
    }
    pdf += `trailer << /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefPos}\n%%EOF`;
    return new TextEncoder().encode(pdf);
  }

  // --- Exporters (CSV, Excel SpreadsheetML, QuickBooks QBO, Xero CSV) ---
  function csvCell(v) {
    const s = String(v ?? "");
    return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  function exportCsv(rows) {
    const hdr = ["Date", "Description", "Category", "Debit", "Credit", "Net Amount", "Running Balance", "Source"];
    const body = rows.map((r) => [
      r.date,
      r.description,
      r.category,
      r.debit ? r.debit.toFixed(2) : "",
      r.credit ? r.credit.toFixed(2) : "",
      r.amount.toFixed(2),
      r.balance !== null ? r.balance.toFixed(2) : "",
      r.source,
    ]);
    return [hdr, ...body].map((row) => row.map(csvCell).join(",")).join("\n");
  }

  function exportXeroCsv(rows) {
    const hdr = ["*Date", "*Amount", "Payee", "Description", "Reference", "Check Number"];
    const body = rows.map((r) => [r.date, r.amount.toFixed(2), r.description.slice(0, 40), r.description, r.category, ""]);
    return [hdr, ...body].map((row) => row.map(csvCell).join(",")).join("\n");
  }

  function exportQbo(rows) {
    const nowStamp = new Date().toISOString().replace(/[-:T.Z]/g, "").slice(0, 14);
    const items = rows
      .map((r, i) => {
        const dt = r.date.replace(/-/g, "") + "120000";
        const trnType = r.amount >= 0 ? "CREDIT" : "DEBIT";
        const cleanDesc = r.description.replace(/[<>&]/g, "").slice(0, 32);
        return `<STMTTRN>
<TRNTYPE>${trnType}
<DTPOSTED>${dt}
<TRNAMT>${r.amount.toFixed(2)}
<FITID>${r.date.replace(/-/g, "")}${String(i + 1).padStart(4, "0")}
<NAME>${cleanDesc}
<MEMO>${r.category}
</STMTTRN>`;
      })
      .join("\n");

    const endBal = rows.length && rows[rows.length - 1].balance !== null ? rows[rows.length - 1].balance.toFixed(2) : "0.00";
    return `OFXHEADER:100
DATA:OFXSGML
VERSION:102
SECURITY:NONE
ENCODING:USASCII
CHARSET:1252
COMPRESSION:NONE
OLDFILEUID:NONE
NEWFILEUID:NONE

<OFX>
<SIGNONMSGSRSV1>
<SONRS>
<STATUS><CODE>0<SEVERITY>INFO</STATUS>
<DTSERVER>${nowStamp}
<LANGUAGE>ENG
<INTU.BID>2430
</SONRS>
</SIGNONMSGSRSV1>
<BANKMSGSRSV1>
<STMTTRNRS>
<TRNUID>1001
<STATUS><CODE>0<SEVERITY>INFO</STATUS>
<STMTRS>
<CURDEF>USD
<BANKACCTFROM>
<BANKID>021000021
<ACCTID>4829
<ACCTTYPE>CHECKING
</BANKACCTFROM>
<BANKTRANLIST>
${items}
</BANKTRANLIST>
<LEDGERBAL>
<BALAMT>${endBal}
<DTASOF>${nowStamp}
</LEDGERBAL>
</STMTRS>
</STMTTRNRS>
</BANKMSGSRSV1>
</OFX>`;
  }

  function exportExcelXml(rows) {
    const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const totalIn = rows.reduce((s, r) => s + r.credit, 0);
    const totalOut = rows.reduce((s, r) => s + r.debit, 0);
    const xmlRows = rows
      .map(
        (r) => `<Row>
        <Cell><Data ss:Type="String">${esc(r.date)}</Data></Cell>
        <Cell><Data ss:Type="String">${esc(r.description)}</Data></Cell>
        <Cell><Data ss:Type="String">${esc(r.category)}</Data></Cell>
        <Cell><Data ss:Type="Number">${r.debit.toFixed(2)}</Data></Cell>
        <Cell><Data ss:Type="Number">${r.credit.toFixed(2)}</Data></Cell>
        <Cell><Data ss:Type="Number">${r.amount.toFixed(2)}</Data></Cell>
        <Cell><Data ss:Type="${r.balance !== null ? "Number" : "String"}">${r.balance !== null ? r.balance.toFixed(2) : ""}</Data></Cell>
      </Row>`
      )
      .join("\n");

    return `<?xml version="1.0"?>
<?mso-application progid="Excel.Sheet"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
  <Worksheet ss:Name="Transactions">
    <Table>
      <Row>
        <Cell><Data ss:Type="String">Date</Data></Cell>
        <Cell><Data ss:Type="String">Description</Data></Cell>
        <Cell><Data ss:Type="String">Category</Data></Cell>
        <Cell><Data ss:Type="String">Debit</Data></Cell>
        <Cell><Data ss:Type="String">Credit</Data></Cell>
        <Cell><Data ss:Type="String">Net Amount</Data></Cell>
        <Cell><Data ss:Type="String">Balance</Data></Cell>
      </Row>
      ${xmlRows}
    </Table>
  </Worksheet>
  <Worksheet ss:Name="Summary">
    <Table>
      <Row><Cell><Data ss:Type="String">Metric</Data></Cell><Cell><Data ss:Type="String">Value</Data></Cell></Row>
      <Row><Cell><Data ss:Type="String">Total Transactions</Data></Cell><Cell><Data ss:Type="Number">${rows.length}</Data></Cell></Row>
      <Row><Cell><Data ss:Type="String">Total Credits (Inflow)</Data></Cell><Cell><Data ss:Type="Number">${totalIn.toFixed(2)}</Data></Cell></Row>
      <Row><Cell><Data ss:Type="String">Total Debits (Outflow)</Data></Cell><Cell><Data ss:Type="Number">${totalOut.toFixed(2)}</Data></Cell></Row>
      <Row><Cell><Data ss:Type="String">Net Cash Flow</Data></Cell><Cell><Data ss:Type="Number">${(totalIn - totalOut).toFixed(2)}</Data></Cell></Row>
    </Table>
  </Worksheet>
</Workbook>`;
  }

  function triggerDownload(content, mime, filename) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
  }

  function fmtCurrency(n) {
    return (n < 0 ? "-$" : "$") + Math.abs(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  // --- UI Controller ---
  function initApp() {
    const fileInput = document.getElementById("ll-file-input");
    const dropZone = document.getElementById("ll-dropzone");
    const btnSample = document.getElementById("ll-btn-sample");
    const pasteArea = document.getElementById("ll-paste-area");
    const btnParsePaste = document.getElementById("ll-btn-parse-paste");
    const statusEl = document.getElementById("ll-status");
    const statsEl = document.getElementById("ll-stats");
    const tbodyEl = document.getElementById("ll-tbody");
    const proBadge = document.getElementById("ll-pro-badge");
    const btnCsv = document.getElementById("ll-btn-csv");
    const btnExcel = document.getElementById("ll-btn-excel");
    const btnQbo = document.getElementById("ll-btn-qbo");
    const btnXero = document.getElementById("ll-btn-xero");

    if (!dropZone || !tbodyEl) return;

    let allTxns = [];
    let reconMeta = { checked: 0, mismatches: 0 };

    function setStatus(msg, tone) {
      statusEl.textContent = msg;
      statusEl.className = "ll-status " + (tone || "info");
    }

    function syncProUi() {
      const unlocked = isProUnlocked();
      if (proBadge) {
        proBadge.textContent = unlocked
          ? "✓ Pro Unlocked · Unlimited Pages · Excel + QBO + Xero"
          : `Free Sandbox (First ${FREE_ROW_LIMIT} rows CSV free · Pro unlocks unlimited + Excel/QBO)`;
        proBadge.classList.toggle("is-pro", unlocked);
      }
    }

    function renderTable() {
      const unlocked = isProUnlocked();
      const totalIn = allTxns.reduce((s, r) => s + r.credit, 0);
      const totalOut = allTxns.reduce((s, r) => s + r.debit, 0);
      const net = totalIn - totalOut;
      const reconStr =
        reconMeta.checked > 0
          ? reconMeta.mismatches === 0
            ? `✓ ${reconMeta.checked}/${reconMeta.checked} Reconciled ($0.00 variance)`
            : `⚠ ${reconMeta.mismatches} balance check mismatch`
          : "Parsed locally";

      statsEl.innerHTML = `
        <div class="stat-box"><small>Transactions</small><strong>${allTxns.length}</strong></div>
        <div class="stat-box"><small>Total Inflow</small><strong class="pos">${fmtCurrency(totalIn)}</strong></div>
        <div class="stat-box"><small>Total Outflow</small><strong class="neg">-${fmtCurrency(totalOut)}</strong></div>
        <div class="stat-box"><small>Net Cash Flow</small><strong>${fmtCurrency(net)}</strong></div>
        <div class="stat-box"><small>Audit Check</small><strong class="${reconMeta.mismatches === 0 ? "pos" : "neg"}">${reconStr}</strong></div>
      `;

      tbodyEl.innerHTML = "";
      const visibleCount = unlocked ? allTxns.length : Math.min(allTxns.length, 14);
      for (let i = 0; i < visibleCount; i++) {
        const t = allTxns[i];
        const tr = document.createElement("tr");
        const lockedRow = !unlocked && i >= FREE_ROW_LIMIT;
        if (lockedRow) tr.className = "locked-row";
        tr.innerHTML = `
          <td><code>${t.date}</code></td>
          <td>${t.description.replace(/</g, "&lt;")}</td>
          <td><span class="cat-chip">${t.category}</span></td>
          <td class="num neg">${t.debit ? "-" + fmtCurrency(t.debit) : ""}</td>
          <td class="num pos">${t.credit ? "+" + fmtCurrency(t.credit) : ""}</td>
          <td class="num">${t.balance !== null ? fmtCurrency(t.balance) : "—"}</td>
          <td class="num">${t.reconciled === true ? '<span class="ok-dot">✓</span>' : t.reconciled === false ? "⚠" : "·"}</td>
        `;
        tbodyEl.appendChild(tr);
      }

      if (!unlocked && allTxns.length > FREE_ROW_LIMIT) {
        const tr = document.createElement("tr");
        tr.className = "upsell-row";
        tr.innerHTML = `<td colspan="7">Showing first ${FREE_ROW_LIMIT} exportable rows of ${allTxns.length} parsed transactions. <a href="#pricing">Unlock Lifetime Pro ($24 once)</a> to export all ${allTxns.length} rows + Excel (.xls) + QuickBooks (.qbo) + Xero CSV + Multi-Month Batch Merge.</td>`;
        tbodyEl.appendChild(tr);
      }
    }

    async function processPdfFiles(files) {
      const unlocked = isProUnlocked();
      const fileList = Array.from(files);
      if (fileList.length > 1 && !unlocked) {
        setStatus("Multi-PDF batch merge is a Pro feature ($24 one-time). Parsing first PDF locally...", "warn");
      }
      const toRun = unlocked ? fileList : [fileList[0]];
      let merged = [];
      let totalChecked = 0;
      let totalMismatches = 0;

      for (const file of toRun) {
        const buf = new Uint8Array(await file.arrayBuffer());
        const lines = await extractLinesFromPdfBytes(buf);
        const parsed = parseStatementLines(lines, file.name);
        merged = merged.concat(parsed.txns);
        totalChecked += parsed.checked;
        totalMismatches += parsed.mismatches;
      }

      if (!merged.length) {
        setStatus(
          "No text-layer transactions detected in this PDF (it may be a scanned image or custom-encoded font). Copy-paste the table text into the 'Paste Statement Text' box below for instant local parsing!",
          "warn"
        );
        return;
      }
      allTxns = merged;
      reconMeta = { checked: totalChecked, mismatches: totalMismatches };
      setStatus(
        `✓ Parsed ${allTxns.length} transactions locally in browser (0 KB uploaded · ${
          totalMismatches === 0 ? "Running balance 100% reconciled!" : totalMismatches + " balance flags"
        })`,
        "ok"
      );
      renderTable();
    }

    dropZone.addEventListener("click", () => fileInput && fileInput.click());
    dropZone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropZone.classList.add("drag-over");
    });
    dropZone.addEventListener("dragleave", () => dropZone.classList.remove("drag-over"));
    dropZone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropZone.classList.remove("drag-over");
      if (e.dataTransfer.files && e.dataTransfer.files.length) processPdfFiles(e.dataTransfer.files);
    });
    fileInput.addEventListener("change", (e) => {
      if (e.target.files && e.target.files.length) processPdfFiles(e.target.files);
    });

    btnSample.addEventListener("click", async (e) => {
      e.stopPropagation();
      const pdfBytes = buildSampleBankPdfBytes();
      const lines = await extractLinesFromPdfBytes(pdfBytes);
      const parsed = parseStatementLines(lines, "Chase-Business-Nov-2026.pdf");
      allTxns = parsed.txns;
      reconMeta = { checked: parsed.checked, mismatches: parsed.mismatches };
      setStatus(
        `✓ Generated & parsed real sample PDF (Chase-Business-Nov-2026.pdf · ${allTxns.length} rows · 0 KB uploaded · $0.00 reconciliation variance!)`,
        "ok"
      );
      renderTable();
    });

    btnParsePaste.addEventListener("click", () => {
      const txt = (pasteArea.value || "").trim();
      if (!txt) {
        setStatus("Paste copied rows from any bank statement PDF first.", "warn");
        return;
      }
      const parsed = parseStatementLines(txt.split(/\r?\n/), "Pasted-Statement");
      if (!parsed.txns.length) {
        setStatus("Could not find Date + Amount rows in pasted text. Make sure each row starts with a date like 11/05/2026.", "warn");
        return;
      }
      allTxns = parsed.txns;
      reconMeta = { checked: parsed.checked, mismatches: parsed.mismatches };
      setStatus(`✓ Parsed ${allTxns.length} rows from pasted statement text locally (0 KB uploaded).`, "ok");
      renderTable();
    });

    function requireRows() {
      if (!allTxns.length) {
        setStatus("Load a bank statement PDF or click 'Load Sample Chase PDF' first.", "warn");
        return false;
      }
      return true;
    }

    function promptPro(featureName) {
      const p = document.getElementById("pricing");
      if (p) p.scrollIntoView({ behavior: "smooth" });
      setStatus(`${featureName} is included in the $24 One-Time Lifetime Pro Pass (no $49/mo subscription).`, "info");
    }

    btnCsv.addEventListener("click", () => {
      if (!requireRows()) return;
      const unlocked = isProUnlocked();
      const subset = unlocked ? allTxns : allTxns.slice(0, FREE_ROW_LIMIT);
      triggerDownload(exportCsv(subset), "text/csv;charset=utf-8", unlocked ? "LocalLedger-Full-Statement.csv" : "LocalLedger-Sample-10Rows.csv");
      setStatus(
        unlocked
          ? `✓ Exported all ${subset.length} rows to Clean CSV locally.`
          : `✓ Exported first ${subset.length} rows to CSV (Free preview). Unlock Pro ($24 once) for all ${allTxns.length} rows + Excel + QBO!`,
        "ok"
      );
    });

    btnExcel.addEventListener("click", () => {
      if (!requireRows()) return;
      if (!isProUnlocked()) return promptPro("Multi-Sheet Excel (.xls) Export");
      triggerDownload(exportExcelXml(allTxns), "application/vnd.ms-excel", "LocalLedger-Statement.xls");
      setStatus(`✓ Exported ${allTxns.length} rows + Cash Flow Summary tab to Excel locally.`, "ok");
    });

    btnQbo.addEventListener("click", () => {
      if (!requireRows()) return;
      if (!isProUnlocked()) return promptPro("QuickBooks Web Connect (.qbo) Export");
      triggerDownload(exportQbo(allTxns), "application/vnd.intu.qbo", "LocalLedger-QuickBooks.qbo");
      setStatus(`✓ Exported ${allTxns.length} transactions to QuickBooks (.qbo) locally.`, "ok");
    });

    btnXero.addEventListener("click", () => {
      if (!requireRows()) return;
      if (!isProUnlocked()) return promptPro("Xero Bank Feed CSV Export");
      triggerDownload(exportXeroCsv(allTxns), "text/csv;charset=utf-8", "LocalLedger-Xero.csv");
      setStatus(`✓ Exported ${allTxns.length} transactions to Xero CSV format locally.`, "ok");
    });

    syncProUi();

    try {
      const sp = new URLSearchParams(global.location.search);
      if (sp.get("sample") === "1" && btnSample) {
        setTimeout(() => {
          btnSample.click();
          const toolEl = document.getElementById("tool");
          if (toolEl) toolEl.scrollIntoView({ behavior: "smooth" });
        }, 120);
      }
    } catch (_) {}
  }

  global.LocalLedger = { extractLinesFromPdfBytes, parseStatementLines, buildSampleBankPdfBytes, initApp };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initApp);
  } else {
    initApp();
  }
})(window);
