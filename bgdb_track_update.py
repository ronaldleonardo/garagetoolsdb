#!/usr/bin/env python3
import json

P = "/root/boardgamesdb/price-track.json"
with open(P) as f:
    t = json.load(f)

entry = {
    "day": 7,
    "cycle": 14,
    "date": "2026-12-21",
    "games": [
        {
            "slug": "ticket-to-ride",
            "name": "Ticket to Ride (2025 Refresh)",
            "old_price": 39.99,
            "new_price": 39.99,
            "changed": False,
            "source": "PROMO, NO EDIT. Amazon /gp/aw/d/B0F8PKN4B7 (4.8 stars, 1,042 ratings, brand lp_asin -> asin_confirmed TRUE): firecrawl gave no usable price, priced read came from the jina route, buybox_json $31.99, In Stock, no ship block, no non-US delivery target. Script reported -20.01% vs stored $39.99 -> EDIT with promo_price false, but two independent x-no-cache jina probes of the same ASIN with ?th=1 (167,393 and 159,934 chars, both 'Delivering to The Dalles 97058' = real US egress, Final URL .../gp/aw/d/B0F8PKN4B7?th=1) both read desktop_buybox_group_1 displayPrice $31.99 / priceAmount 31.99 with real offerListingIds and buyingOptionType NEW, 'Ships from and sold by Amazon.com.', '$31.99 with 20 percent savings' AND 'Typical price: $39.99' (with the 90-day median price explanation) on the main buybox, Amazon's Choice, 30K+ bought in past month, In Stock x5 ('Only 4 left' first render, 'Only 1 left' second). The script's promo detector only scans 900 chars either side of the buybox blob and missed the Typical price block sitting ~3.5k chars upstream in the mobile layout; the single 'Limited time deal' hit (+8.7k) belongs to an Amazon Basics comparison carousel, not this listing. Per policy a Typical-price wrapped offer is a timeboxed promo: stored $39.99 HELD, not edited. The reference Typical price is exactly the stored $39.99, so no correction is due either. Watch: re-read on cycle 15 day 7 (2026-12-28); edit trigger from here is $35.99 or below.",
        },
        {
            "slug": "under-falling-skies",
            "name": "Under Falling Skies",
            "old_price": 29.99,
            "new_price": 29.99,
            "changed": False,
            "source": "UNVERIFIED, NO FEATURED OFFER, 10th consecutive buybox-less cycle. Amazon /gp/aw/d/B08HGS1QYT: pricing pass parsed no price (firecrawl route, non-US delivery warning, not in stock), asin_confirmed TRUE via brand lp_asin (4.2 stars, right PDP). Two independent x-no-cache jina probes with ?th=1 (173,052 and 140,130 chars, both 'Delivering to The Dalles 97058' = real US egress, Title 'CGE Under Falling Skies Board Game ...', right product): ZERO displayPrice, ZERO priceAmount, ZERO offerListingId, ZERO percent-savings line, ZERO List Price, 'No featured offers available' x1 on each render; the second render also showed 'Only 3 left in stock (more on the way)' but no buybox blob and no price. Nothing valid to read -> stored $29.99 held, NOT edited, NOT carried forward as confirmed. Buy-link decision (live non-Amazon offer or drop the Amazon link) stays overdue.",
        },
        {
            "slug": "uno",
            "name": "Uno",
            "old_price": 11.82,
            "new_price": 11.82,
            "changed": False,
            "source": "Amazon /gp/aw/d/B07P6MZPK3 (4.8 stars, brand lp_asin -> asin_confirmed TRUE): jina route, buybox_json $11.55, In Stock, no ship block, no non-US delivery target, promo_price false. -2.28% vs stored $11.82 -> under the 10% line -> no edit. Ninth consecutive cycle inside the $11.5-11.8 band, clean US offer.",
        },
        {
            "slug": "wavelength",
            "name": "Wavelength",
            "old_price": 32.0,
            "new_price": 32.0,
            "changed": False,
            "source": "Amazon /gp/aw/d/B07T446163 (4.8 stars, 5,200 ratings, brand lp_asin -> asin_confirmed TRUE): jina route, buybox_json $34.94, In Stock, no ship block, no non-US delivery target, promo_price false. +9.19% vs stored $32.00 -> 26 cents under the $35.20 trigger -> no edit. Fifth consecutive read at the $34.94 level, so the divergence is chronic; standing normalize $32.00 -> $34.94 applies only on the next edit that touches this row.",
        },
        {
            "slug": "wingspan",
            "name": "Wingspan",
            "old_price": 55.0,
            "new_price": 55.0,
            "changed": False,
            "source": "Amazon /gp/aw/d/B07YQ641NQ (4.8 stars, final_url -> asin_confirmed TRUE): jina route, buybox_json $55.00, In Stock, no ship block, no non-US delivery target, promo_price false. Exact match vs stored $55.00 -> +0.00% -> no edit. Fifth consecutive exact block, row stable at list.",
        },
        {
            "slug": "wingspan-solo",
            "name": "Wingspan (Solo Mode)",
            "old_price": 55.0,
            "new_price": 55.0,
            "changed": False,
            "source": "Same product/ASIN as wingspan (B07YQ641NQ) -> $55.00 carried over from the verified wingspan read above. No separate listing, no separate fetch. Keep.",
        },
    ],
    "note": "Cycle 14 day 7, FINAL day of cycle 14 (taken 2026-12-21 06:0x UTC). 0 price changes -> data.mjs was NOT edited -> NO astro build and NO systemctl restart this run; git status verified clean at HEAD 231bcbf before. HEADLINE: the only EDIT candidate was a promo. TICKET TO RIDE B0F8PKN4B7 read $31.99 = -20.01% vs stored $39.99 and the script flagged EDIT, but two independent US-egress x-no-cache renders both carry 'Typical price: $39.99' plus '$31.99 with 20 percent savings' on the main buybox (Amazon-sold, In Stock, 4 and 1 left across the two renders), so the visible price is a timeboxed deal and per policy stored $39.99 is HELD; the Typical price equals stored exactly so no correction is due. Detector note: price_fetch.py's promo check scans only 900 chars around the buybox blob and missed the Typical price block ~3.5k chars upstream on this mobile layout, so mobile renders can hide a Typical-price wrapper from promo_price; the independent probe caught it. Rest of the block: wingspan $55.00 exact (5th straight), wingspan-solo carried from the same ASIN, uno $11.55 at -2.28%, wavelength $34.94 at +9.19% (5th read at that level, 26 cents under the $35.20 trigger, standing normalize 32.00 -> 34.94 on next edit). PROBLEM ROW: UNDER FALLING SKIES B08HGS1QYT is unverified for a 10th consecutive cycle; firecrawl gave a non-US no-price render and two US-egress probes hit the right PDP (CGE Under Falling Skies) with zero price fields and 'No featured offers available', so stored $29.99 is held, nothing invented, nothing carried forward as confirmed, and the buy-link decision stays overdue. SYSTEM NOTE: firecrawl failed on ticket-to-ride and returned a non-US no-price render on under-falling-skies; the other four priced reads came from the jina route with the per-ASIN timeout wrapper. All four priced rows returned asin_confirmed true (brand_lp x3, final_url x1), In Stock, no ship block, no non-US delivery target and promo_price false; zero hangs, zero dead-ASIN stalls, whole block under 4 minutes, no rate-limit retries. CYCLE 14 SUMMARY (7 blocks, 36 rows, 4 edits): codenames 24.97 -> 21.22 (day 2, -15.02%), mysterium 48.32 -> 42.47 (day 4, -12.11%), pandemic 35.56 -> 39.99 (day 5, +12.46%), spirit-island 44.99 -> 57.33 (day 5, +27.43%); all four promo-audited clean on two independent renders. CARRY-FORWARD FLAGS unchanged: castle-combo B0DHWGS11S buybox-less (re-ASIN or non-Amazon buy link), under-falling-skies B08HGS1QYT unverified 10+ cycles (buy-link decision overdue), sprawlopolis B0DP3H8S4N buyable third-party only at $39.95 held (Button Shy direct or different ASIN), azul primary B0719HFT6H dead (repoint to B077MZ2MPW), cascadia primary B08ZLBJ45S dead (repoint to B093H8RGXX), herd-mentality B093HBBMPT promo watch re-read after 2026-12-19 07:55 UTC (next natural read cycle 15 day 3, 2026-12-24).",
}

t["day"] = 7
t["cycle"] = 14
t["last_updated"] = "2026-12-21"
t["next"] = {
    "day": 1,
    "cycle": 15,
    "games": ["7-wonders-duel", "azul", "blank-slate", "cascadia", "castle-combo"],
}
t["log"].insert(0, entry)

with open(P, "w") as f:
    json.dump(t, f, indent=1, ensure_ascii=False)
    f.write("\n")

print("updated", P, "log entries", len(t["log"]), "next", t["next"])
