#!/usr/bin/env python3
"""
Builds LocalLedger (ledger.meloza.app) static site + standalone offline Pro ZIP deliverable.
"""
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
ASSETS = ROOT / "assets"
DELIV_DIR = Path("/Users/zhanghucheng/Documents/盈利/deliverables/dist-first")
CONFIG_PATH = ROOT / "config.json"

DEFAULT_CFG = {
    "domain": "ledger.meloza.app",
    "creem_url": "https://www.creem.io/product/REPLACE_ME",
    "price_usd": 24,
    "has_demo_video": False,
}


def load_config():
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return {**DEFAULT_CFG, **cfg}
    CONFIG_PATH.write_text(json.dumps(DEFAULT_CFG, indent=2), encoding="utf-8")
    return DEFAULT_CFG


def header_html(is_offline=False):
    nav = (
        '<span class="brand-tag">OFFLINE PRO EDITION · UNLOCKED</span>'
        if is_offline
        else '<nav class="nav-links">'
        '<a href="#tool">Live Converter</a>'
        '<a href="#why">Why Zero-Upload?</a>'
        '<a href="#pricing" class="cta-sm">Get Lifetime Pro ($24)</a>'
        "</nav>"
    )
    return f"""
    <header class="site-hdr">
      <a class="brand" href="./index.html">Local<span>Ledger</span> <span class="brand-tag">Zero-Upload · Offline Safe</span></a>
      {nav}
    </header>"""


def footer_html(is_offline=False):
    if is_offline:
        return """
        <footer class="site-ftr">
          <div>LocalLedger Pro Offline Edition · 0 KB uploaded, works completely offline in Chrome/Edge/Safari/Firefox.</div>
          <div>Support: support@meloza.app</div>
        </footer>"""
    return """
    <footer class="site-ftr">
      <div>© 2026 LocalLedger by Meloza · Built for bookkeepers &amp; SMBs tired of $49/mo cloud bank-statement traps.</div>
      <div style="display:flex;gap:16px;flex-wrap:wrap;">
        <a href="./terms.html">Terms</a>
        <a href="./privacy.html">Privacy</a>
        <a href="./refund.html">Refunds</a>
        <a href="mailto:support@meloza.app">support@meloza.app</a>
      </div>
    </footer>"""


def build_index_html(cfg, is_offline=False):
    creem_url = cfg["creem_url"]
    price = cfg["price_usd"]
    video_block = ""
    if not is_offline and cfg.get("has_demo_video"):
        video_block = """
        <div class="video-showcase">
          <video autoplay muted loop playsinline controls poster="./assets/demo-poster.jpg">
            <source src="./assets/localledger-demo-16x9.mp4" type="video/mp4" />
          </video>
        </div>"""

    hero_html = (
        """
        <section class="hero" style="padding:26px 0 18px;">
          <div class="eyebrow">✓ Lifetime Offline Pro Edition Activated · 0 Bytes Uploaded</div>
          <h1 style="font-size:2.1rem;">Bank Statement PDF → CSV, Excel, QuickBooks (.qbo) &amp; Xero</h1>
        </section>"""
        if is_offline
        else f"""
        <section class="hero">
          <div class="eyebrow">Built from r/Bookkeeping &amp; Trustpilot 1-star complaints · $0/mo forever</div>
          <h1>Convert Bank Statement PDFs to CSV, Excel &amp; QuickBooks — Without Uploading Them to Anyone's Cloud.</h1>
          <p class="lead">
            Stop paying <strong>$49/month</strong> to cloud SaaS tools (or getting trapped by "$1.99 trial → $49/mo" PDF scam sites).
            LocalLedger parses your statements <strong>100% inside your browser</strong>, reconciles every running balance down to <strong>$0.00</strong>,
            and exports clean CSV, Excel, QuickBooks <code>.qbo</code>, and Xero files.
          </p>
          <div class="trust-strip">
            <span>✓ Airplane-mode safe (literally 0 KB sent over network)</span>
            <span>✓ Automatic running-balance math verification</span>
            <span>✓ Multi-month PDF merge + auto-categorization</span>
            <span>✓ ${price} once — never pay a monthly fee again</span>
          </div>
          {video_block}
        </section>"""
    )

    marketing_sections = (
        ""
        if is_offline
        else f"""
        <section class="section" id="why">
          <h2>Why Bookkeepers &amp; Founders Are Ditching $49/mo Cloud Converters</h2>
          <p class="sub">Uploading client or business bank statements to random cloud servers is a compliance headache — and paying $588/year just to turn a PDF table into CSV is absurd.</p>
          <div class="compare-grid">
            <div class="card">
              <h3>🚨 Sketchy "$1.99 Trial" PDF Sites</h3>
              <ul>
                <li>Lure you in for $1.99, then silently charge <strong>$49.99/month</strong></li>
                <li>Impossible-to-find cancel buttons &amp; ignored refund emails</li>
                <li>Your private financial statements sit on unknown servers</li>
              </ul>
            </div>
            <div class="card">
              <h3>☁️ Enterprise Cloud Parsers ($39–$60/mo)</h3>
              <ul>
                <li>$468–$720/year subscription just to extract CSV/QBO files</li>
                <li>Strict monthly page caps &amp; per-client seat pricing</li>
                <li>Forces client bank PDFs through third-party cloud storage</li>
              </ul>
            </div>
            <div class="card" style="border-color:#0f766e;background:#f4fbf9;">
              <h3>🔒 LocalLedger Browser Studio (${price} Once)</h3>
              <ul>
                <li><strong>100% local in-browser PDF parsing</strong> — verify with DevTools Network tab (0 requests!)</li>
                <li><strong>Auto running-balance reconciliation</strong> flags any missing penny instantly</li>
                <li><strong>Direct accounting exports</strong>: Clean CSV, Multi-Sheet Excel, QuickBooks <code>.qbo</code>, Xero CSV</li>
                <li><strong>Keep the standalone offline file forever</strong> — zero subscription, zero lock-in</li>
              </ul>
            </div>
          </div>
        </section>

        <section class="section" id="pricing">
          <div class="pricing-box">
            <div class="pricing-top">
              <div>
                <div style="color:#34d399;font-weight:800;font-size:0.82rem;text-transform:uppercase;letter-spacing:0.06em;">Founding Bookkeeper Lifetime License</div>
                <h2 style="text-align:left;margin:4px 0 0;color:#fff;">LocalLedger Pro + Offline App</h2>
              </div>
              <div class="price-tag">${price} <small>USD once · save $560+/yr</small></div>
            </div>
            <ul>
              <li>✓ Unlimited pages &amp; unlimited transactions locally</li>
              <li>✓ Batch drop 12 monthly PDFs → 1 merged annual ledger</li>
              <li>✓ Multi-Sheet Excel (.xls) with Cash Flow Summary tab</li>
              <li>✓ QuickBooks Web Connect (.qbo) + Xero CSV export</li>
              <li>✓ Automatic running-balance reconciliation audit</li>
              <li>✓ Instant download: Standalone Offline HTML5 App (.zip)</li>
            </ul>
            <a class="btn btn-primary" href="{creem_url}" target="_blank" rel="noopener">
              Get LocalLedger Pro Lifetime (${price} One-Time) →
            </a>
            <div class="guarantee">Instant automated download after Creem checkout · 14-day no-questions-asked refund guarantee · support@meloza.app</div>
          </div>
        </section>"""
    )

    css_tag = (
        f"<style>{(ASSETS / 'style.css').read_text(encoding='utf-8')}</style>"
        if is_offline
        else '<link rel="stylesheet" href="./assets/style.css" />'
    )
    js_tag = (
        f"<script>window.__LOCALLEDGER_PRO_OFFLINE__ = true;</script>\n<script>{(ASSETS / 'localledger.js').read_text(encoding='utf-8')}</script>"
        if is_offline
        else '<script src="./assets/localledger.js"></script>'
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LocalLedger — Zero-Upload Bank Statement PDF to CSV, Excel &amp; QuickBooks ($24 Once)</title>
  <meta name="description" content="Convert bank statement PDFs to CSV, Excel, QuickBooks (.qbo), and Xero 100% locally in your browser. Zero cloud uploads, automatic balance reconciliation, $24 one-time." />
  <link rel="canonical" href="https://{cfg['domain']}/" />
  <meta property="og:title" content="LocalLedger — Zero-Upload Bank Statement PDF to CSV / Excel / QBO ($24 Once)" />
  <meta property="og:description" content="Stop paying $49/mo to upload private bank statements to the cloud. Convert locally in your browser with automatic $0.00 balance verification." />
  <meta property="og:type" content="website" />
  {css_tag}
</head>
<body>
  <div class="wrap">
    {header_html(is_offline)}
    {hero_html}

    <section class="tool-shell" id="tool">
      <div class="tool-topbar">
        <span class="pro-badge" id="ll-pro-badge">Loading...</span>
        <span class="privacy-pill">✈ 0 KB Uploaded · Disconnect Wi-Fi &amp; Test It</span>
      </div>

      <div class="dropzone" id="ll-dropzone">
        <input type="file" id="ll-file-input" accept="application/pdf,.pdf" multiple hidden />
        <h3>Drop One or More Bank Statement PDFs Here</h3>
        <p>Parsed 100% in your browser memory using native decompression — nothing ever leaves your computer.</p>
        <div class="drop-actions">
          <button type="button" class="btn btn-dark" onclick="event.stopPropagation();document.getElementById('ll-file-input').click();">Choose Bank PDF(s)</button>
          <button type="button" class="btn btn-ghost" id="ll-btn-sample">✨ Load Sample Chase Business PDF (26 Txns)</button>
        </div>
      </div>

      <div class="ll-status" id="ll-status">Ready — drop a text-based bank statement PDF or click "Load Sample Chase Business PDF" to see instant local parsing + reconciliation.</div>

      <div class="stats-grid" id="ll-stats"></div>

      <div class="export-bar">
        <button type="button" class="btn btn-dark" id="ll-btn-csv">⬇ Export Clean CSV</button>
        <button type="button" class="btn btn-primary" id="ll-btn-excel">📊 Export Excel (.xls) · Pro</button>
        <button type="button" class="btn btn-ghost" id="ll-btn-qbo">🧾 Export QuickBooks (.qbo) · Pro</button>
        <button type="button" class="btn btn-ghost" id="ll-btn-xero">📘 Export Xero CSV · Pro</button>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Description</th>
              <th>Category</th>
              <th class="num">Debit</th>
              <th class="num">Credit</th>
              <th class="num">Balance</th>
              <th class="num">Audit</th>
            </tr>
          </thead>
          <tbody id="ll-tbody">
            <tr><td colspan="7" style="text-align:center;color:#64748b;padding:24px;">No statement loaded yet — click "Load Sample Chase Business PDF" above to preview instant parsing.</td></tr>
          </tbody>
        </table>
      </div>

      <details class="paste-box">
        <summary>Have a complex or encrypted bank PDF? Paste copied statement text here (100% local fallback)</summary>
        <textarea id="ll-paste-area" placeholder="11/01/2026 STRIPE PAYOUT ACH CREDIT +4,820.00 23,270.00&#10;11/02/2026 AWS CLOUD INFRASTRUCTURE -312.40 22,957.60"></textarea>
        <button type="button" class="btn btn-ghost" id="ll-btn-parse-paste">Parse Pasted Rows Locally</button>
      </details>
    </section>

    {marketing_sections}
    {footer_html(is_offline)}
  </div>
  {js_tag}
</body>
</html>"""


def build_claim_html(cfg):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Download LocalLedger Pro — Instant Access</title>
  <meta name="robots" content="noindex, nofollow" />
  <link rel="stylesheet" href="./assets/style.css" />
</head>
<body>
  <div class="wrap">
    {header_html(False)}
    <div class="prose">
      <h1>Your LocalLedger Pro License &amp; Offline App Are Ready!</h1>
      <p>Thank you! Unlimited Pro mode is now unlocked in this browser AND your standalone offline LocalLedger Pro ZIP is decrypting privately right now.</p>
      <div id="claim-status" class="ll-status ok">Decrypting your offline Pro package...</div>
      <div id="claim-actions" style="display:none;margin-top:16px;display:flex;gap:10px;flex-wrap:wrap;">
        <button id="btn-redownload" class="btn btn-primary">Download LocalLedger Pro ZIP Again</button>
        <a class="btn btn-dark" href="./index.html">Open Unlocked Converter →</a>
      </div>
      <p style="margin-top:20px;font-size:0.88rem;color:#475569;">Lost your download or need help? Forward your Creem receipt to <a href="mailto:support@meloza.app">support@meloza.app</a>.</p>
    </div>
    {footer_html(False)}
  </div>
  <script>
  (async () => {{
    const statusEl = document.getElementById("claim-status");
    const actionsEl = document.getElementById("claim-actions");
    const btnEl = document.getElementById("btn-redownload");
    try {{
      const params = new URLSearchParams(window.location.search);
      const f = params.get("f");
      const k = params.get("k");
      const outName = params.get("n") || "LocalLedger-Pro-Offline-v1.0.zip";
      if (!f || !k) {{
        statusEl.className = "ll-status warn";
        statusEl.textContent = "Missing download token. Please open the redirect URL from your completed Creem checkout.";
        return;
      }}
      window.history.replaceState(null, "", window.location.pathname);
      try {{ localStorage.setItem("localledger_pro_unlocked", "pro"); }} catch (_) {{}}

      const pad = "=".repeat((4 - (k.length % 4)) % 4);
      const b64 = (k + pad).replace(/-/g, "+").replace(/_/g, "/");
      const rawKey = Uint8Array.from(atob(b64), c => c.charCodeAt(0));

      const resp = await fetch("./downloads/" + encodeURIComponent(f));
      if (!resp.ok) throw new Error("Encrypted package fetch failed (" + resp.status + ")");
      const buf = new Uint8Array(await resp.arrayBuffer());
      const iv = buf.slice(0, 12);
      const data = buf.slice(12);
      const cryptoKey = await crypto.subtle.importKey("raw", rawKey, {{ name: "AES-GCM" }}, false, ["decrypt"]);
      const decrypted = await crypto.subtle.decrypt({{ name: "AES-GCM", iv }}, cryptoKey, data);
      const blobUrl = URL.createObjectURL(new Blob([decrypted], {{ type: "application/zip" }}));

      const trigger = () => {{
        const a = document.createElement("a");
        a.href = blobUrl;
        a.download = outName;
        document.body.appendChild(a);
        a.click();
        a.remove();
      }};
      trigger();
      statusEl.textContent = "✓ Pro unlocked & download started: " + outName;
      actionsEl.style.display = "flex";
      btnEl.onclick = trigger;
    }} catch (err) {{
      statusEl.className = "ll-status warn";
      statusEl.textContent = "Decryption error: " + (err && err.message ? err.message : String(err));
    }}
  }})();
  </script>
</body>
</html>"""


def build_legal_page(cfg, title, body_html):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{title} — LocalLedger</title><link rel="stylesheet" href="./assets/style.css" /></head>
<body><div class="wrap">{header_html(False)}<div class="prose"><h1>{title}</h1>{body_html}</div>{footer_html(False)}</div></body></html>"""


def main():
    cfg = load_config()
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "assets").mkdir(parents=True, exist_ok=True)
    (DOCS / "downloads").mkdir(parents=True, exist_ok=True)
    DELIV_DIR.mkdir(parents=True, exist_ok=True)

    shutil.copy2(ASSETS / "style.css", DOCS / "assets" / "style.css")
    shutil.copy2(ASSETS / "localledger.js", DOCS / "assets" / "localledger.js")

    (DOCS / "index.html").write_text(build_index_html(cfg, is_offline=False), encoding="utf-8")
    (DOCS / "claim.html").write_text(build_claim_html(cfg), encoding="utf-8")
    (DOCS / "terms.html").write_text(
        build_legal_page(
            cfg,
            "Terms of Service",
            "<p>LocalLedger Pro is sold as a one-time lifetime digital license for personal, small business, and bookkeeping client workflows. Always review exported financial totals before filing taxes. No recurring subscriptions.</p>",
        ),
        encoding="utf-8",
    )
    (DOCS / "privacy.html").write_text(
        build_legal_page(
            cfg,
            "Privacy Policy",
            "<p>LocalLedger parses PDF bank statements 100% locally inside your browser using native Web APIs. Zero financial files or transaction rows ever leave your machine. Payments are handled securely by Creem.io.</p>",
        ),
        encoding="utf-8",
    )
    (DOCS / "refund.html").write_text(
        build_legal_page(
            cfg,
            "14-Day Refund Policy",
            "<p>If LocalLedger does not cleanly parse your bank statements or save you from monthly converter fees, email <a href='mailto:support@meloza.app'>support@meloza.app</a> within 14 days with your Creem receipt for a full 100% refund.</p>",
        ),
        encoding="utf-8",
    )
    (DOCS / "CNAME").write_text(cfg["domain"] + "\n", encoding="utf-8")
    (DOCS / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: https://{cfg['domain']}/sitemap.xml\n", encoding="utf-8")
    (DOCS / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>https://{cfg['domain']}/</loc></url>\n"
        f"</urlset>\n",
        encoding="utf-8",
    )

    offline_html = build_index_html(cfg, is_offline=True)
    readme = (
        "LocalLedger Pro — Offline Desktop Edition (v1.0)\n"
        "================================================\n\n"
        "1. Double-click `LocalLedger-Pro-Offline.html` to open in Chrome, Edge, Safari, or Firefox.\n"
        "2. Works 100% offline — even with Wi-Fi completely turned off. 0 bytes ever leave your computer.\n"
        "3. Drop one or multiple monthly bank statement PDFs -> review auto-reconciled rows -> export Clean CSV, Multi-Sheet Excel (.xls), QuickBooks (.qbo), or Xero CSV.\n"
        "4. For scanned or custom-font PDFs, use the built-in local Paste Statement Text box.\n\n"
        "Support: support@meloza.app\n"
    )
    zip_path = DELIV_DIR / "LocalLedger-Pro-Offline-v1.0.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("LocalLedger-Pro-Offline.html", offline_html)
        zf.writestr("README-START-HERE.txt", readme)

    print(f"Built LocalLedger site at {DOCS} and offline deliverable at {zip_path} ({zip_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
