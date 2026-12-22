#!/usr/bin/env python3
"""Independent x-no-cache jina probe for BGDB promo audit / OOS check."""
import re, subprocess, sys

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
BASE = "https://r.jina.ai/https://www.amazon.com/gp/aw/d/"


def fetch(asin, th=True, timeout=180):
    url = BASE + asin + ("?th=1&psc=1" if th else "")
    p = subprocess.run(
        ["curl", "-4", "-s", "-m", str(timeout),
         "-H", f"User-Agent: {UA}", "-H", "x-no-cache: true", url],
        capture_output=True, timeout=timeout + 15,
    )
    return p.stdout.decode("utf-8", "ignore")


def report(asin, md):
    print(f"=== {asin} len={len(md)} ===")
    if not md:
        print("EMPTY")
        return
    for pat in [r"Title:[^\n]*", r"Final URL:[^\n]*",
                r"Deliver(?:ing)? to[^\n]{0,60}"]:
        for m in re.findall(pat, md)[:3]:
            print("HDR", m[:160])
    bb = re.search(r'(?:desktop|mobile)_buybox_group_1":', md)
    if bb:
        win = md[bb.start():bb.start() + 700]
        print("BB", win[:500].replace("\n", " "))
    else:
        print("BB none")
    for label, pat in [
        ("savings", r"\$[\d,]+\.\d\d with \d+ percent savings"),
        ("list", r"List Price: \$[\d,]+\.?\d*"),
        ("typical", r"Typical price[^\n]{0,40}"),
        ("dealtxt", r"(?:Limited time deal|Holiday deal|Black Friday Deal|Deal ends|Ends in|Deal of the Day)[^\n]{0,60}"),
        ("coupon", r"(?:coupon|Coupon)[^\n]{0,60}"),
        ("instock", r"In Stock|Only \d+ left in stock[^\n]{0,30}"),
        ("unavail", r"Currently unavailable[^\n]{0,60}|No featured offers available"),
        ("countdown", r"NO_OF_(?:HOURS|MINUTES|SECONDS)"),
        ("soldby", r"Ships from[^\n]{0,40}|sold by[^\n]{0,40}|MerchantId[^\n]{0,30}"),
    ]:
        hits = re.findall(pat, md)
        print(f"{label}: n={len(hits)}")
        for h in hits[:4]:
            print("   ", str(h)[:160].replace("\n", " "))


if __name__ == "__main__":
    for asin in sys.argv[1:]:
        md = fetch(asin)
        open(f"/tmp/{asin}-probe.md", "w").write(md)
        report(asin, md)
