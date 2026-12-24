# Affiliate programs and product feeds

Researched 2026-12-01 from public listings. **Most sources are third-party affiliate directories (FlexOffers, Shopper.com, affi.io, Affilitizer, Lasso, UpPromote) and they often disagree** on networks, rates and whether a program is open. Treat every rate and status below as *to verify on the network's own page* before applying. Joining any program needs the owner's approval (`CLAUDE.md`).

Why this matters: affiliate networks give approved publishers **product feeds** (the whole catalog with sale and regular prices, images, colors and links, usually updated daily). That's the permitted way to get the data the stores' terms of use don't allow us to scrape, and the links earn commission.

## Start here: networks that cover many stores at once

| Network | Why | Feeds / API | Notes |
|---|---|---|---|
| **FlexOffers** | Has listings for almost every store below: Dooney & Bourke, ILoveDooney, Vera Bradley, Brahmin, Tory Burch, Coach, Kate Spade, Michael Kors, Rebecca Minkoff, Saks Off 5th, Nordstrom Rack, Macy's, Dillard's, Belk | Publisher datafeeds/API (confirm which advertisers include feeds) | One application, then apply to each advertiser. Some listings are marked closed or deactivated. |
| **Sovrn Commerce** (ex-VigLink) | One account monetizes links to thousands of merchants without per-brand approval for many | **Product Data API** and a price-comparison API ([developer docs](https://viglink-developer-center.readme.io/reference/prod-data-api)) | Built for exactly this kind of site; lower commission than direct programs. Listed as a network for Brahmin and Nordstrom Rack. |
| **Rakuten Advertising** | Official network for Nordstrom and Bloomingdale's; listed for Macy's, Saks Off 5th, Rebecca Minkoff, Coach Outlet | Product catalog datafeeds and a publisher API | Per-advertiser approval. Rakuten.com "cash back" pages are a consumer program, not this. |
| **CJ Affiliate** | Listed for Michael Kors (US/Canada), Macy's, Belk, Dillard's | Product feeds / product search API | Per-advertiser approval. |
| **Awin / ShareASale** | Michael Kors (EU profiles), Rebecca Minkoff | Product feeds | Mostly non-US listings for these brands. |
| **Ascend by Partnerize** (ex-Pepperjam) | Dooney & Bourke (a Pepperjam case study exists), Rebecca Minkoff | Product feeds | |

## Brand by brand

| Store | Networks listed | Commission seen (unverified) | Status / notes |
|---|---|---|---|
| **Dooney & Bourke** (live) | Perform[cb], Ascend by Partnerize, FlexOffers | 3% (Partnerize) to 10.4% (FlexOffers) | Perform[cb] lists it open, contact dooneyandbourke@performcb.com. One FlexOffers listing says deactivated. |
| **ILoveDooney** (live) | FlexOffers; Shopper.com | 5–10% | Separate authorized retailer with its own program. Its terms restrict using the Dooney name in ads. |
| **Vera Bradley** (live) | FlexOffers (main and Outlet); 2 networks per Affilitizer | 0.8% to 8% | Wide disagreement; check the network page. |
| **Brahmin** (live) | FlexOffers, Sovrn Commerce | 1.6% (FlexOffers) to 6% | No official affiliate page found. 10-day cookie on FlexOffers. |
| **Tory Burch** (live) | FlexOffers (US listing possibly closed), Admitad; regional programs | 1% to 5–10% | No Rakuten publisher program found (Rakuten.com is consumer cash back). Unclear for the US. |
| **Coach / Coach Outlet** | Rakuten Advertising, Commission Factory, FlexOffers (regional) | 5% to 10% | Strongest candidate to unlock a store we can't reach at all. |
| **Kate Spade / Outlet** | Commission Factory, FlexOffers, Daisycon (EU), Admitad | 5–10% (some listings far lower) | Same parent as Coach (Tapestry). |
| **Michael Kors** | CJ Affiliate (US/Canada), Awin (EU), Commission Factory, FlexOffers | 1.6% to 5%; Awin EU: 5% full price, 3% markdown | Terms prohibit scraping, so this is the only route. |
| **Longchamp** | none found | – | No US affiliate program found. |
| **Rebecca Minkoff** | FlexOffers, Rakuten Advertising, Partnerize, Awin | 2% to 4% | Cloudflare blocks our bot, so a feed is the only route. |
| **Nordstrom / Nordstrom Rack** | Rakuten Advertising (official for Nordstrom); FlexOffers, Sovrn for Rack | up to ~11% Nordstrom; ~4% Rack | Nordstrom's own page names Rakuten. |
| **Bloomingdale's** | Rakuten Advertising (official page) | – | [Bloomingdale's affiliate page](https://www.bloomingdales.com/b/about-us/affiliate-program-network-partner) |
| **Macy's** | CJ or Rakuten (sources disagree), FlexOffers, Sovrn | 2.4% to 6% | Datafeed listed among materials. |
| **Saks Off 5th** | FlexOffers, Rakuten Advertising | ~4% | |
| **Dillard's** | FlexOffers, CJ (one directory marks both closed) | ~3% | 1-day cookie reported. |
| **Belk** | CJ Affiliate | 4–7% | |

## Suggested order
1. **Sovrn Commerce**: one account, many merchants, a product data API built for price comparison. Fastest way to cover lots of stores.
2. **FlexOffers**: one application unlocks listings for nearly every brand above, including the four live stores whose terms forbid scraping.
3. **Rakuten Advertising** (Nordstrom, Bloomingdale's, Coach) and **CJ** (Michael Kors, Macy's, Belk) for the bigger names, once PursePrice has some traffic to show.
4. **Dooney & Bourke via Perform[cb]**, directly, since it's the site's largest store.

What networks usually check when you apply: a live HTTPS site with real content (done), an About page, a privacy policy and an affiliate disclosure (added with this change), a way to contact you (today a GitHub issues link; an email such as `hello@purseprice.com` through Cloudflare Email Routing would look more established), and sometimes traffic numbers.

## Sources
- Dooney & Bourke: [Perform[cb]](https://www.performcb.com/?p=42445), [FlexOffers](https://www.flexoffers.com/affiliate-programs/dooney-bourke-affiliate-program), [affi.io](https://affi.io/m/dooney), [Shopper.com](https://www.shopper.com/partnerships/dooney-com-affiliate-program), [Pepperjam case study](https://www.pepperjam.com/hubfs/Pepperjam_CaseStudy_Dooney_10.0.pdf)
- ILoveDooney: [FlexOffers](https://www.flexoffers.com/affiliate-programs/ilovedooney-affiliate-program/), [Shopper.com](https://shopper.com/partnerships/ilovedooney-com-affiliate-program), [affi.io](https://affi.io/m/ilovedooney)
- Vera Bradley: [FlexOffers](https://www.flexoffers.com/affiliate-programs/vera-bradley-affiliate-program/), [FlexOffers Outlet](https://www.flexoffers.com/affiliate-programs/vera-bradley-outlet-affiliate-program/), [Affilitizer](https://www.affilitizer.com/programs/verabradley.com), [Lasso](https://getlasso.co/affiliate/vera-bradley-designs-inc/), [Shopper.com](https://shopper.com/partnerships/verabradley-com-affiliate-program)
- Brahmin: [FlexOffers](https://www.flexoffers.com/affiliate-programs/brahmin-com-affiliate-program/), [Shopper.com](https://shopper.com/partnerships/brahmin-com-affiliate-program), [Affilitizer](https://www.affilitizer.com/programs/brahmin.com), [affi.io](https://affi.io/m/brahmin)
- Tory Burch: [FlexOffers](https://www.flexoffers.com/affiliate-programs/tory-burch-affiliate-program/), [Admitad](https://www.admitad.com/store/offers/tory-burch-affiliate-program/), [affi.io](https://affi.io/m/tory-burch), [Shopper.com](https://shopper.com/partnerships/toryburch-com-affiliate-program)
- Coach: [Commission Factory](https://www.commissionfactory.com/advertiser-directory/coach-outlet-affiliate-program/76681), [UpPromote](https://uppromote.com/affiliate-directory/coach-outlet/), [FlexOffers](https://www.flexoffers.com/affiliate-programs/coach-affiliate-program), [Shopper.com](https://www.shopper.com/partnerships/coachoutlet-com-affiliate-program), [Lasso](https://getlasso.co/affiliate/coach-outlet/)
- Kate Spade: [Commission Factory](https://commissionfactory.com/advertiser-directory/kate-spade-affiliate-program/65218), [FlexOffers](https://www.flexoffers.com/affiliate-programs/kate-spade-affiliate-program/), [Shopper.com](https://shopper.com/partnerships/katespade-com-affiliate-program), [UpPromote](https://uppromote.com/affiliate-directory/kate-spade/)
- Michael Kors: [UpPromote](https://uppromote.com/affiliate-directory/michael-kors/), [Awin](https://ui.awin.com/merchant-profile/7166), [FlexOffers](https://www.flexoffers.com/affiliate-programs/michael-kors-affiliate-program), [Lasso](https://getlasso.co/affiliate/michael-kors/), [Shopper.com](https://shopper.com/partnerships/michaelkors-com-affiliate-program)
- Rebecca Minkoff: [FlexOffers](https://www.flexoffers.com/affiliate-programs/rebecca-minkoff-affiliate-program/), [Affilitizer](https://www.affilitizer.com/programs/rebeccaminkoff.com), [RevShare](https://www.revshare.so/programs/advertiser/rebecca-minkoff-3795e89e), [affi.io](https://affi.io/m/rebecca-minkoff-us)
- Nordstrom / Rack: [Nordstrom: how to work with us](https://nordstrom.gcs-web.com/work-us-0), [Affilimate](https://affilimate.com/programs/nordstrom-affiliate-program/), [LinkClicky](https://linkclicky.com/affiliate-program/nordstrom-rack/), [FlexOffers](https://www.flexoffers.com/affiliate-programs/nordstrom-rack-affiliate-program)
- Bloomingdale's: [official affiliate page](https://www.bloomingdales.com/b/about-us/affiliate-program-network-partner)
- Macy's: [Geniuslink](https://geniuslink.com/blog/macys-affiliate-program/), [FlexOffers](https://www.flexoffers.com/affiliate-programs/macys-com-affiliate-program), [Referly](https://www.referly.so/affiliate-programs/macys)
- Saks Off 5th: [FlexOffers](https://www.flexoffers.com/affiliate-programs/saks-off-5th-affiliate-program), [affi.io](https://affi.io/m/saks-off-5th), [Shopper.com](https://shopper.com/partnerships/saksoff5th-com-affiliate-program)
- Dillard's: [FlexOffers](https://www.flexoffers.com/affiliate-programs/dillards-inc-affiliate-program/), [Lasso](https://getlasso.co/affiliate/dillards/), [affi.io](https://affi.io/m/dillards)
- Belk: [Post Affiliate Pro](https://www.postaffiliatepro.com/affiliate-program-directory/belk-affiliate-program), [FlexOffers](https://www.flexoffers.com/affiliate-programs/belk-affiliate-program/)
- Feeds and APIs: [Sovrn Product Data API](https://viglink-developer-center.readme.io/reference/prod-data-api), [Rakuten product feed overview](https://rakutenadvertising.com/?p=7734)
