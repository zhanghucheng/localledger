#!/usr/bin/env python3
"""
Builds LocalLedger (ledger.meloza.app) static site, high-intent competitor & bank SEO pages,
GEO llms.txt, IndexNow key, sitemap.xml + standalone offline Pro ZIP deliverable.
"""
from datetime import date
import html
import json
import shutil
import zipfile
from pathlib import Path

from seo_pages import HOMEPAGE_FAQS, SEO_PAGES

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
    "indexnow_key": "9d2f6a8c4e1b7d3a5f0c8e2b6a9d4f1c",
}


def load_config():
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return {**DEFAULT_CFG, **cfg}
    CONFIG_PATH.write_text(json.dumps(DEFAULT_CFG, indent=2), encoding="utf-8")
    return DEFAULT_CFG


def build_jsonld(cfg, faqs, page_url, page_title, include_app=False):
    graph = []
    if include_app:
        graph.append(
            {
                "@type": "SoftwareApplication",
                "name": "LocalLedger Pro",
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Web Browser, macOS, Windows, Linux (100% Client-Side Offline HTML5)",
                "url": f"https://{cfg['domain']}/",
                "description": "100% offline browser-local bank statement PDF to CSV, Multi-Sheet Excel (.xls), QuickBooks (.qbo), and Xero converter with zero cloud uploads and automatic $0.00 running-balance reconciliation.",
                "offers": {
                    "@type": "Offer",
                    "price": str(cfg["price_usd"]),
                    "priceCurrency": "USD",
                    "availability": "https://schema.org/InStock",
                    "url": cfg["creem_url"],
                },
            }
        )
    if faqs:
        graph.append(
            {
                "@type": "FAQPage",
                "name": page_title,
                "url": page_url,
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in faqs
                ],
            }
        )
    payload = {"@context": "https://schema.org", "@graph": graph}
    return f'<script type="application/ld+json">{json.dumps(payload, ensure_ascii=False)}</script>'


def render_faq_html(faqs, heading="Frequently Asked Questions"):
    items = "\n".join(
        f"""<details class="faq-item"{' open' if idx == 0 else ''}>
          <summary>{html.escape(q)}</summary>
          <p>{html.escape(a)}</p>
        </details>"""
        for idx, (q, a) in enumerate(faqs)
    )
    return f"""
    <section class="section" id="faq">
      <h2>{html.escape(heading)}</h2>
      <p class="sub">Security, QuickBooks/Xero compatibility, and why zero-upload local parsing beats $49/mo cloud tools.</p>
      <div class="faq-list">{items}</div>
    </section>"""


def render_guides_hub_html(exclude_slug=None):
    cards = []
    for p in SEO_PAGES:
        if p["slug"] == exclude_slug:
            continue
        cards.append(
            f"""<a class="guide-card" href="./{p['slug']}.html">
              <strong>{html.escape(p['nav_label'])} →</strong>
              <span>{html.escape(p['meta_desc'])}</span>
            </a>"""
        )
    return f"""
    <section class="section" id="guides">
      <h2>Bookkeeper Comparisons &amp; Offline Accounting Guides</h2>
      <p class="sub">See how LocalLedger compares against $49/mo cloud statement parsers and "$1.99 trial" traps.</p>
      <div class="guide-grid">{''.join(cards)}</div>
      <div class="sister-strip">
        <div><strong>More Zero-Subscription Indie Tools by Meloza:</strong> Privacy-first utilities built to protect your margins.</div>
        <div class="sister-links">
          <a href="https://ratios.meloza.app" target="_blank" rel="noopener">RatioPack (Etsy 5-Ratio 300 DPI Packer)</a>
          <a href="https://marginkit.meloza.app" target="_blank" rel="noopener">MarginKit (SaaS &amp; Payment Fee Calculators)</a>
          <a href="https://mcpkit.meloza.app" target="_blank" rel="noopener">MCPKit (AI Config &amp; Rules Generators)</a>
          <a href="https://play.meloza.app" target="_blank" rel="noopener">Meloza Play (Daily Logic Puzzles)</a>
        </div>
      </div>
    </section>"""


def header_html(is_offline=False, is_subpage=False):
    if is_offline:
        nav = '<span class="brand-tag">OFFLINE PRO EDITION · UNLOCKED</span>'
    elif is_subpage:
        nav = (
            '<nav class="nav-links">'
            '<a href="./index.html?sample=1#tool">Live Converter</a>'
            '<a href="./docuclipper-alternative.html">vs DocuClipper</a>'
            '<a href="./convert-bank-statement-pdf-to-qbo-quickbooks-offline.html">PDF to .QBO Guide</a>'
            '<a href="#pricing" class="cta-sm">Get Lifetime Pro ($24)</a>'
            "</nav>"
        )
    else:
        nav = (
            '<nav class="nav-links">'
            '<a href="#tool">Live Converter</a>'
            '<a href="./docuclipper-alternative.html">vs Cloud Tools</a>'
            '<a href="#faq">FAQ</a>'
            '<a href="#pricing" class="cta-sm">Get Lifetime Pro ($24)</a>'
            "</nav>"
        )
    return f"""
    <header class="site-hdr">
      <a class="brand" href="./index.html">Local<span>Ledger</span> <span class="brand-tag">Zero-Upload · Offline Safe</span></a>
      {nav}
    </header>"""


def analytics_tag() -> str:
    return (
        '<script data-meloza-analytics="ledger">'
        "(function(){try{if(location.protocol!=='https:'||navigator.webdriver||"
        "/bot|crawl|spider|slurp|headless|lighthouse|pagespeed|gtmetrix|pingdom|curl|wget|python/i.test(navigator.userAgent||''))return;"
        "var s='ledger',d=new Date(Date.now()+288e5).toISOString().slice(0,10).replace(/-/g,'_'),"
        "b='https://abacus.jasoncameron.dev/hit/meloza_analytics_9f4c2e8a/';"
        "fetch(b+'pv_'+s+'_'+d,{mode:'cors',keepalive:true}).catch(function(){});"
        "fetch(b+'tot_'+s,{mode:'cors',keepalive:true}).catch(function(){});"
        "var k='_mz_uv_'+s+'_'+d;if(!localStorage.getItem(k)){localStorage.setItem(k,'1');"
        "fetch(b+'uv_'+s+'_'+d,{mode:'cors',keepalive:true}).catch(function(){});}"
        "}catch(e){}})();</script>"
    )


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
        <a href="./docuclipper-alternative.html">DocuClipper Alternative</a>
        <a href="./bankstatementconverter-alternative.html">BankStatementConverter Alternative</a>
        <a href="./convert-bank-statement-pdf-to-qbo-quickbooks-offline.html">PDF to QBO</a>
        <a href="./llms.txt">llms.txt</a>
        <a href="./terms.html">Terms</a>
        <a href="./privacy.html">Privacy</a>
        <a href="./refund.html">Refunds</a>
        <a href="mailto:support@meloza.app">support@meloza.app</a>
      </div>
    </footer>
    """ + analytics_tag()


def pricing_section_html(cfg):
    price = cfg["price_usd"]
    creem_url = cfg["creem_url"]
    return f"""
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
          <div class="hero-actions">
            <button type="button" class="btn btn-dark" onclick="document.getElementById('tool').scrollIntoView({{behavior:'smooth'}});setTimeout(()=>document.getElementById('ll-btn-sample').click(),180);">
              ✨ Test Sample Chase PDF Live (0 KB Uploaded)
            </button>
            <a class="btn btn-primary" href="{creem_url}" target="_blank" rel="noopener">
              ⚡ Get Lifetime Pro — ${price} Once
            </a>
          </div>
          <div class="savings-note">Replaces $39–$60/mo cloud statement converters ($560+/yr saved) · Free 10-row CSV sandbox unlocked below</div>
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
        {pricing_section_html(cfg)}
        {render_faq_html(HOMEPAGE_FAQS)}
        {render_guides_hub_html()}"""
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
    jsonld_tag = (
        ""
        if is_offline
        else build_jsonld(
            cfg,
            HOMEPAGE_FAQS,
            f"https://{cfg['domain']}/",
            "LocalLedger — Zero-Upload Bank Statement PDF to CSV, Excel & QuickBooks",
            include_app=True,
        )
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
  <meta property="og:url" content="https://{cfg['domain']}/" />
  <meta property="og:image" content="https://{cfg['domain']}/assets/demo-poster.jpg" />
  <meta name="twitter:card" content="summary_large_image" />
  {jsonld_tag}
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


def build_seo_page_html(cfg, page):
    slug = page["slug"]
    page_url = f"https://{cfg['domain']}/{slug}.html"
    price = cfg["price_usd"]
    creem_url = cfg["creem_url"]

    rows_html = "\n".join(
        f"<tr><td><strong>{html.escape(r[0])}</strong></td><td>{html.escape(r[1])}</td><td class='hl'>{html.escape(r[2])}</td></tr>"
        for r in page["comp_rows"]
    )
    video_html = (
        """
        <div class="video-showcase">
          <video autoplay muted loop playsinline controls poster="./assets/demo-poster.jpg">
            <source src="./assets/localledger-demo-16x9.mp4" type="video/mp4" />
          </video>
        </div>"""
        if cfg.get("has_demo_video")
        else ""
    )
    jsonld = build_jsonld(cfg, page["faqs"], page_url, page["title"], include_app=True)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(page['title'])}</title>
  <meta name="description" content="{html.escape(page['meta_desc'])}" />
  <link rel="canonical" href="{page_url}" />
  <meta property="og:title" content="{html.escape(page['title'])}" />
  <meta property="og:description" content="{html.escape(page['meta_desc'])}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{page_url}" />
  <meta property="og:image" content="https://{cfg['domain']}/assets/demo-poster.jpg" />
  <meta name="twitter:card" content="summary_large_image" />
  {jsonld}
  <link rel="stylesheet" href="./assets/style.css" />
</head>
<body>
  <div class="wrap">
    {header_html(False, is_subpage=True)}
    <section class="hero">
      <div class="eyebrow">{html.escape(page['eyebrow'])}</div>
      <h1>{html.escape(page['h1'])}</h1>
      <p class="lead">{html.escape(page['lead'])}</p>
      <div class="hero-actions">
        <a class="btn btn-dark" href="./index.html?sample=1#tool">✨ Test Free Live PDF Converter (0 KB Uploaded)</a>
        <a class="btn btn-primary" href="{creem_url}" target="_blank" rel="noopener">⚡ Get LocalLedger Pro — ${price} Once</a>
      </div>
      <div class="trust-strip">
        <span>✓ 0 KB Sent Over Network</span>
        <span>✓ Row-by-Row $0.00 Balance Audit</span>
        <span>✓ CSV + Excel + QuickBooks (.qbo) + Xero</span>
        <span>✓ Standalone Offline App Included</span>
      </div>
      {video_html}
    </section>

    <section class="section" style="padding-top:8px;">
      <div class="comp-table-wrap">
        <table class="comp-table">
          <thead>
            <tr>
              <th>Comparison Factor</th>
              <th>{html.escape(page['competitor_name'])}</th>
              <th class="hl">LocalLedger Studio (${price} Once)</th>
            </tr>
          </thead>
          <tbody>
            {rows_html}
          </tbody>
        </table>
      </div>

      <article class="prose" style="max-width:860px;">
        {page['body_html']}
        <div style="margin-top:24px;padding:18px 20px;background:#f0fdf9;border:1px solid #a7dfd3;border-radius:12px;display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;">
          <div>
            <strong>Test LocalLedger right now with Wi-Fi off:</strong>
            <div style="font-size:0.9rem;color:#475569;">Load the 26-row Chase sample or drop your own bank PDF—no login or credit card required.</div>
          </div>
          <a class="btn btn-primary" href="./index.html?sample=1#tool">Open Zero-Upload Converter →</a>
        </div>
      </article>
    </section>

    {pricing_section_html(cfg)}
    {render_faq_html(page['faqs'], heading=f"{page['nav_label']} — Common Questions")}
    {render_guides_hub_html(exclude_slug=slug)}
    {footer_html(False)}
  </div>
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


def build_legal_page(cfg, slug, title, body_html):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{title} — LocalLedger</title><link rel="canonical" href="https://{cfg['domain']}/{slug}" /><link rel="stylesheet" href="./assets/style.css" /></head>
<body><div class="wrap">{header_html(False)}<div class="prose"><h1>{title}</h1>{body_html}</div>{footer_html(False)}</div></body></html>"""


def build_llms_txt(cfg):
    base = f"https://{cfg['domain']}"
    guide_lines = "\n".join(
        f"- [{p['title']}]({base}/{p['slug']}.html): {p['meta_desc']}"
        for p in SEO_PAGES
    )
    return f"""# LocalLedger (ledger.meloza.app)

> LocalLedger is a 100% browser-local, zero-upload bank statement PDF to CSV, Multi-Sheet Excel (.xls), QuickBooks Web Connect (.qbo), and Xero converter. It parses electronic bank statement PDFs directly inside browser RAM (0 bytes sent over the network, works with Wi-Fi off) and automatically audits row-by-row running balances down to $0.00 variance.

## Key Facts & Pricing
- **Live Zero-Upload Converter & Sandbox**: {base}/ (Includes 1-click 26-transaction Chase Business PDF sample + free 10-row CSV export without login or credit card)
- **Pricing**: ${cfg['price_usd']} USD one-time lifetime license (replaces $39-$79/month cloud subscriptions like DocuClipper, BankStatementConverter, Dext/AutoEntry, and dark-pattern "$1.99 trial -> $49.99/mo" PDF sites)
- **Checkout (Creem Merchant of Record)**: {cfg['creem_url']}
- **Privacy & Offline Architecture**: Uses native Web `DecompressionStream('deflate')` in local RAM. Zero servers, zero third-party cloud OCR. Includes a standalone single-file Offline Desktop HTML5 App (`LocalLedger-Pro-Offline.html`).

## Supported Workflows & Exports
- **Inputs**: Native electronic PDF statements from Chase, Bank of America, Wells Fargo, Citi, Capital One, Mercury, Relay, Wise, and global banks—plus a 100% local Paste Statement Text fallback.
- **Reconciliation Audit**: Automatically checks `Prev Balance - Debit + Credit = Ending Balance` across every row and multi-month batch merge.
- **Outputs**: Clean CSV, Multi-Sheet Excel (`.xls` with Category Cash Flow Summary tab), QuickBooks Online & Desktop Web Connect (`.qbo` with deterministic `FITID` deduplication), and Xero Bank Feed CSV.

## Competitor Comparisons & Accounting Tutorials
{guide_lines}

## Sister Zero-Subscription Tools by Meloza
- [RatioPack](https://ratios.meloza.app): 100% local Etsy printable wall art 5-ratio & verified 300 DPI ZIP packer ($19 once).
- [MarginKit](https://marginkit.meloza.app): Global SaaS payment fee & LLM API profit margin calculators.
- [MCPKit](https://mcpkit.meloza.app): Visual Model Context Protocol (MCP) & AI coding rules generators.
- [Meloza Play](https://play.meloza.app): Daily logic puzzle arcade & printable A4 PDF puzzle books.
"""


def main():
    cfg = load_config()
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "assets").mkdir(parents=True, exist_ok=True)
    (DOCS / "downloads").mkdir(parents=True, exist_ok=True)
    DELIV_DIR.mkdir(parents=True, exist_ok=True)

    for media_name in ("demo-poster.jpg", "localledger-demo-16x9.mp4"):
        if (DOCS / "assets" / media_name).exists() and not (ASSETS / media_name).exists():
            shutil.copy2(DOCS / "assets" / media_name, ASSETS / media_name)
        if (ASSETS / media_name).exists():
            shutil.copy2(ASSETS / media_name, DOCS / "assets" / media_name)

    shutil.copy2(ASSETS / "style.css", DOCS / "assets" / "style.css")
    shutil.copy2(ASSETS / "localledger.js", DOCS / "assets" / "localledger.js")

    (DOCS / "index.html").write_text(build_index_html(cfg, is_offline=False), encoding="utf-8")
    for page in SEO_PAGES:
        (DOCS / f"{page['slug']}.html").write_text(build_seo_page_html(cfg, page), encoding="utf-8")

    (DOCS / "claim.html").write_text(build_claim_html(cfg), encoding="utf-8")
    (DOCS / "terms.html").write_text(
        build_legal_page(
            cfg,
            "terms.html",
            "Terms of Service",
            "<p>LocalLedger Pro is sold as a one-time lifetime digital license for personal, small business, and bookkeeping client workflows. Always review exported financial totals before filing taxes. No recurring subscriptions.</p>",
        ),
        encoding="utf-8",
    )
    (DOCS / "privacy.html").write_text(
        build_legal_page(
            cfg,
            "privacy.html",
            "Privacy Policy",
            "<p>LocalLedger parses PDF bank statements 100% locally inside your browser using native Web APIs. Zero financial files or transaction rows ever leave your machine. Payments are handled securely by Creem.io.</p>",
        ),
        encoding="utf-8",
    )
    (DOCS / "refund.html").write_text(
        build_legal_page(
            cfg,
            "refund.html",
            "14-Day Refund Policy",
            "<p>If LocalLedger does not cleanly parse your bank statements or save you from monthly converter fees, email <a href='mailto:support@meloza.app'>support@meloza.app</a> within 14 days with your Creem receipt for a full 100% refund.</p>",
        ),
        encoding="utf-8",
    )

    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    (DOCS / "CNAME").write_text(cfg["domain"] + "\n", encoding="utf-8")
    ik = cfg["indexnow_key"].strip()
    (DOCS / f"{ik}.txt").write_text(ik, encoding="utf-8")
    (DOCS / "llms.txt").write_text(build_llms_txt(cfg), encoding="utf-8")

    (DOCS / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nDisallow: /claim.html\nDisallow: /downloads/\n\n"
        f"User-agent: OAI-SearchBot\nAllow: /\n\n"
        f"User-agent: ChatGPT-User\nAllow: /\n\n"
        f"User-agent: PerplexityBot\nAllow: /\n\n"
        f"User-agent: ClaudeBot\nAllow: /\n\n"
        f"Sitemap: https://{cfg['domain']}/sitemap.xml\n",
        encoding="utf-8",
    )

    today = date.today().isoformat()
    indexed_paths = (
        [""]
        + [f"{p['slug']}.html" for p in SEO_PAGES]
        + ["terms.html", "privacy.html", "refund.html"]
    )
    urls_xml = "\n".join(
        f"  <url><loc>https://{cfg['domain']}/{path}</loc><lastmod>{today}</lastmod></url>"
        for path in indexed_paths
    )
    (DOCS / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls_xml}\n</urlset>\n',
        encoding="utf-8",
    )

    # Standalone offline Pro ZIP deliverable (does NOT overwrite docs/downloads/*.enc)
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

    print(f"Built LocalLedger ({len(indexed_paths)} indexed URLs + llms.txt + IndexNow) at {DOCS}")


if __name__ == "__main__":
    main()
