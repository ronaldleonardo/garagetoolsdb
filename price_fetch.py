#!/usr/bin/env python3
"""Fetch live Amazon US buybox prices for a list of ASINs.

Route 1 (primary, verified 2026-10-10..13):
  Firecrawl LAN (192.168.18.4:3002) POST /v1/scrape on
  https://www.amazon.com/gp/aw/d/<ASIN>   <- mobile "aw" PDP, not bot-walled

Route 2 (FALLBACK, verified 2026-10-14):
  https://r.jina.ai/https://www.amazon.com/gp/aw/d/<ASIN>   (anonymous, no key)
  Firecrawl started returning a degraded page for BULKY items (air compressors):
  the buybox is replaced by outOfStockBuyBox_feature_div plus
  "This item cannot be shipped to your selected delivery location"
  (its egress has no proper US delivery ZIP for heavy items). Jina's fetch
  resolves to a real US location ("Delivering to The Dalles 97058") and renders
  the full buybox, including a desktop_buybox_group_1 JSON blob. So: whenever
  Firecrawl yields no price / shows the ship-block message, retry via jina
  before calling the product unverified. Lightweight items still work on
  route 1, jina is just the fallback (be polite: ~6s between jina calls).

The price lives in an escaped JSON blob in the markdown:
  mobile_buybox_group_1   (route 1)  or  desktop_buybox_group_1 (route 2)
  {"displayPrice":"$24.69","priceAmount":24.69,...}

Routes that are DEAD, do not waste time on them:
  - r.jina.ai/<dp url>          -> "Continue shopping" wall
  - r.jina.ai/<s?k= search>     -> intermittent, mostly walled now
  - Firecrawl /clp/<ASIN>       -> 404, route removed
  - Firecrawl /dp/<ASIN>        -> bot wall (UA header does not help)
  - Firecrawl proxy=stealth     -> 500 on this server
  - /gp/aod/ajax, /gp/offer-listing, /gp/aw/ol -> 344-byte empty stub
  - SerpAPI                     -> key exhausted
  - camelcamelcamel via proxy   -> security verification block

Usage:
  python3 price_fetch.py B01FW3U26G B005GLQCKA ...
  python3 price_fetch.py --json '{"B01FW3U26G": 23.08, ...}'   # compare against stored
"""
import json, re, subprocess, sys, time, urllib.request

FIRECRAWL = "http://192.168.18.4:3002/v1/scrape"
JINA = "https://r.jina.ai/https://www.amazon.com/gp/aw/d/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"


def fetch(asin, tries=4, gap=8, timeout=120):
    """Return markdown for the mobile PDP via Firecrawl, or '' on failure."""
    for _ in range(tries):
        try:
            req = urllib.request.Request(
                FIRECRAWL,
                data=json.dumps({
                    "url": f"https://www.amazon.com/gp/aw/d/{asin}",
                    "formats": ["markdown"],
                }).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            r = urllib.request.urlopen(req, timeout=timeout)
            md = json.loads(r.read().decode("utf-8", "ignore")).get("data", {}).get("markdown", "")
            if len(md) > 5000 and "$" in md:
                return md
        except Exception:
            pass
        time.sleep(gap)
    return ""


def jina_fetch(asin, tries=3, gap=10, timeout=150):
    """Fallback: r.jina.ai on the mobile PDP. Anonymous, ~20 req/min cap.

    Uses curl -4 instead of urllib: this LXC has a global IPv6 address but no
    working IPv6 route to r.jina.ai, so urllib hangs on the AAAA record until
    the full timeout (each attempt burned 150s, which made a 5-ASIN batch look
    dead for half an hour). curl -4 connects over IPv4 immediately.
    """
    for _ in range(tries):
        try:
            p = subprocess.run(
                ["curl", "-4", "-s", "-m", str(timeout),
                 "-H", f"User-Agent: {UA}", "-H", "x-no-cache: true", JINA + asin],
                capture_output=True, timeout=timeout + 15,
            )
            md = p.stdout.decode("utf-8", "ignore")
            if len(md) > 5000:
                return md
        except Exception:
            pass
        time.sleep(gap)
    return ""


def parse(md, asin):
    """Extract buybox price and metadata. Returns dict."""
    out = {"asin": asin}

    # 1. buybox JSON blob. Most reliable.
    #    Firecrawl markdown escapes the quotes (\"desktop_buybox_group_1\"), jina
    #    usually returns it unescaped ({"desktop_buybox_group_1":...). Handle both,
    #    otherwise the parser falls through to the "X percent savings" regex and
    #    happily picks up a price from a comparison-table row further down the page
    #    (seen 2026-12-02 on Sunex 2569: buybox $145.19, table row $180.85).
    bb = None
    for pat in (
        r'(?:mobile|desktop)\\*_buybox\\*_group\\*_1\\*"?:',
        r'(?:mobile|desktop)_buybox_group_1":',
    ):
        bb = re.search(pat, md)
        if bb:
            break
    if bb:
        win = md[bb.start():bb.start() + 3000]
        # The blob can be an ARRAY of buying options (verified 2026-12-26 TH
        # XS1500 Pro: [{PRIME_SAVINGS_UPSELL $89.99}, {NEW $99.99}]). Always
        # prefer the NEW entry; the first priceAmount is often the Prime-only
        # upsell price. Older single-object blobs have no buyingOptionType and
        # fall through to the first priceAmount as before.
        entries = []
        for e in re.findall(r'\{[^{}]*\}', win):
            e2 = e.replace('\\"', '"')
            pa = re.search(r'"priceAmount"\s*:\s*([\d.]+)', e2)
            bt = re.search(r'"buyingOptionType"\s*:\s*"([A-Z_]+)', e2)
            if pa:
                entries.append((bt.group(1) if bt else None, float(pa.group(1))))
        chosen = next((pr for bt, pr in entries if bt == "NEW"), None)
        if chosen is not None:
            out["price"] = chosen
            out["price_src"] = "buybox_json"
            out["buybox_option"] = "NEW"
        else:
            m2 = re.search(r'\\*"priceAmount\\*":\s*([\d.]+)', win) or \
                 re.search(r'"priceAmount":\s*([\d.]+)', win)
            m3 = re.search(r'\\*"displayPrice\\*":\s*\\*"\$([\d,]+\.\d\d)', win) or \
                 re.search(r'"displayPrice":\s*"\$([\d,]+\.\d\d)"', win)
            if m2:
                out["price"] = float(m2.group(1))
                out["price_src"] = "buybox_json"
            elif m3:
                out["price"] = float(m3.group(1).replace(",", ""))
                out["price_src"] = "buybox_json"
    if "price" not in out:
        # 2. fallback: "X with N percent savings" - lowest confidence, flag it
        m = re.search(r'\$([\d,]+\.\d\d) with \d+ percent savings', md)
        if m:
            out["price"] = float(m.group(1).replace(",", ""))
            out["price_src"] = "savings_line_LOWCONF"

    m = re.search(r'List Price: \$([\d,]+\\.?\d*\d)', md)
    if m:
        out["list_price"] = m.group(1)

    # Promo/deal flag: Amazon's "Typical price" wrapper marks a temporary deal.
    # Locking a deal price into data.mjs leaves the card stale the day the deal
    # ends. B0GL9RL3XS on 2026-12-04 read $84.99 vs "Typical price: $94.95"
    # (exactly -10.49%, i.e. it would have tripped the edit rule) purely because
    # of the deal. A plain "List Price" discount is standing MSRP pricing and is
    # NOT flagged here.
    anchor = bb.start() if bb else 0
    out["promo_price"] = "Typical price" in md[max(0, anchor - 900):anchor + 900]

    # Deal badge (added 2026-12-05). The title block renders
    #   "Limited time deal   $25.19 with 37 percent savings"
    # ~14k chars BEFORE the buybox blob (B01G5EA74I render). "Limited time deal"
    # on its own appears 9x per page (related-item carousels, sponsored rows), so
    # a page-wide match false-positives; the carousels render "[List:$69.99]"
    # instead of "with N percent savings". Tying the badge to the exact buybox
    # price keeps them out. Without this, a -15.99% ANCEL reading ($29.99 stored
    # vs a $25.19 deal) would have passed as a legitimate EDIT.
    if "price" in out and not out["promo_price"]:
        deal_pat = (r"Limited time deal\s*\$" +
                    re.escape(f"{out['price']:.2f}") + r" with \d+ percent savings")
        if re.search(deal_pat, md):
            out["promo_price"] = True

    # Mobile layout gap (added 2026-12-21): on some /gp/aw/d renders the
    # "Typical price" block sits ~3.5k chars BEFORE the buybox blob, outside
    # the 900-char window above. Ticket to Ride B0F8PKN4B7 read buybox $31.99
    # ('$31.99 with 20 percent savings', 'Typical price: $39.99') and the
    # script reported promo_price false -> an EDIT would have locked a
    # timeboxed deal. Tie Typical price to this exact price's savings line.
    if "price" in out and not out["promo_price"]:
        typ_pat = (r"\$" + re.escape(f"{out['price']:.2f}") +
                   r" with \d+ percent savings[\s\S]{0,400}?Typical price")
        if re.search(typ_pat, md):
            out["promo_price"] = True

    # ASIN guard.
    # Primary: the brand store link carries lp_asin, confirms the right PDP.
    # Secondary (added 2026-12-04): some listings have no brand-store link at all
    # (2 of 5 obd2-scanner cards today), so lp_asin alone reads "unconfirmed"
    # even when the PDP resolved fine. Accept jina's own "Final URL" header, or
    # the page's th= gallery links, both of which are generated for the product
    # actually rendered: a redirect to another ASIN would carry that ASIN
    # instead. Deliberately not "any link on the page", so related-item rows
    # cannot satisfy the guard.
    if f"lp_asin={asin}" in md:
        out["asin_confirmed"] = True
        out["asin_confirmed_via"] = "brand_lp"
    elif re.search(r"Final URL: https://www\.amazon\.com/(?:gp/aw/d|dp)/" + asin + r"(?:\?|\s|$)", md):
        out["asin_confirmed"] = True
        out["asin_confirmed_via"] = "final_url"
    elif re.search(r"gp/aw/d/" + asin + r"\?th=", md):
        out["asin_confirmed"] = True
        out["asin_confirmed_via"] = "gallery_link"
    else:
        out["asin_confirmed"] = False

    # Mobile PDP often says "Only 6 left in stock - order soon." instead of "In Stock".
    out["in_stock"] = ("In Stock" in md) or ("left in stock" in md)
    # Detect a foreign egress render (added 2026-12-07). Firecrawl's server
    # sometimes resolves the PDP to a NON-US delivery location and then prices
    # an international third-party offer as if it were the US buybox:
    #   2026-12-06 the-crew B084GP7X3P -> 'Deliver to Singapore', '$4.99 delivery
    #     December 15 - January 25', seller A33BUW0UC6W05V, $13.07 (-12.58%).
    #   2026-12-07 uno B07P6MZPK3 -> 'Deliver to Singapore', 'Delivery January
    #     24 - 26', seller 'Dacar Direct', $17.00 (+43.82%).
    # Both passed the lp_asin guard and were only caught by hand, because
    # ship_block above only matches the "cannot be shipped..." message.
    # A genuine US render prints the destination WITH a 5-digit ZIP
    # ("Delivering to The Dalles 97058"); a foreign one prints a bare country.
    _del = re.search(r"Deliver(?:ing)? to\s*([^\n\]\)]{0,40})", md)
    if _del and not re.search(r"\b9\d{4}\b", _del.group(1)):
        out["delivery_non_us"] = True
    out["ship_block"] = "cannot be shipped to your selected delivery location" in md
    out["is_prime"] = "Or Prime members get FREE delivery" in md

    m = re.search(r'([\d.]+) out of 5 stars', md)
    if m:
        out["rating"] = m.group(1)

    m = re.search(r'([\d,]+) ratings', md)
    if m:
        out["reviews"] = m.group(1)
    return out


def main():
    args = sys.argv[1:]
    stored = {}
    if args and args[0] == "--json":
        stored = {k: float(str(v).replace("$", "")) for k, v in json.loads(args[1]).items()}
        asins = list(stored)
    else:
        asins = args

    results = {}
    for asin in asins:
        md = fetch(asin)
        src_route = "firecrawl"
        if not md:
            print(f"{asin}  firecrawl failed, trying jina...")
            md = jina_fetch(asin)
            src_route = "jina"
        p = parse(md, asin) if md else {"asin": asin}
        # Firecrawl gives a degraded page (no buybox / ship-blocked) for bulky items:
        # retry the same PDP through jina before declaring it unverified.
        # Also retry when the render is ship-blocked or only a "savings_line"
        # priced it: a degraded page can scrape a RELATED-ITEM row's price, and
        # blindly trusting the fallback parser produced a bogus +320% reading
        # on B0B3LGW2KH (2026-12-02, $102.90 belonged to another product).
        needs_jina = (
            "price" not in p
            or p.get("ship_block")
            or p.get("delivery_non_us")
            or p.get("price_src") != "buybox_json"
        )
        if md and needs_jina and src_route == "firecrawl":
            jmd = jina_fetch(asin)
            if jmd:
                jp = parse(jmd, asin)
                if "price" in jp:
                    p = jp
                    src_route = "jina"
        if md and "price" in p and (p.get("delivery_non_us") or float(p["price"]) > 50000):
            # 2026-12-25 B0122Q83T4: firecrawl non-US render emitted priceAmount
            # 442472.09 (garbage) and the jina retry returned no price, so the
            # bogus number survived as an EDIT candidate. Never trust money from
            # a non-US render or a 6-figure buybox on these tools.
            p.pop("price", None)
            p["price_src"] = "dropped_untrusted"
        if not md:
            results[asin] = {"asin": asin, "error": "fetch failed on all retries"}
            print(f"{asin}  FETCH FAILED")
            continue
        results[asin] = p
        p["route"] = src_route
        line = f"{asin}  [{src_route}]  "
        if "price" in p:
            line += f"live ${p['price']:.2f}  ({p['price_src']})"
            if asin in stored:
                old = float(str(stored[asin]).replace("$", ""))
                pct = (p["price"] - old) / old * 100
                p["stored"] = old
                p["pct_change"] = round(pct, 2)
                p["action"] = "EDIT" if abs(pct) >= 10 else "skip (<10%)"
                if p.get("promo_price") and p["action"] == "EDIT":
                    p["action"] = "HOLD (promo price)"
                line += f"  stored ${old:.2f}  {pct:+.2f}%  {p['action']}"
        else:
            line += "NO PRICE PARSED"
        if not p.get("asin_confirmed"):
            line += "  [WARN asin not confirmed]"
        if p.get("ship_block"):
            line += "  [WARN delivery-location ship block]"
        if p.get("delivery_non_us"):
            line += "  [WARN non-US delivery location]"
        if not p.get("in_stock"):
            line += "  [WARN not in stock]"
        print(line)

    print("\n" + json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
