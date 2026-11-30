# Endpoint feasibility

Probed 2026-11-30 20:19 (UTC) from GitHub Actions as `PursePriceBot/1.0 (+https://purseprice.com/bot.html)`: terms first, then robots.txt, then at most one request per endpoint. Bot protection is recorded, never worked around.

## Summary for the owner (2026-11-30)

**Terms of use decide most of this list, not technology.** Checked from GitHub Actions and confirmed by hand where noted:

| Store | Terms on automated access | Technical access | Verdict |
|---|---|---|---|
| Coach, Coach Outlet, Kate Spade | not readable (home page blocked) | Akamai bot protection | Excluded; affiliate feed is the only route |
| Michael Kors | "The framing, mirroring, scraping or data-mining of the Sites … is strictly prohibited." | open (Cloudflare, no challenge); 734 sale items; `start`/`sz` paging disallowed by robots.txt | Excluded by terms; affiliate feed or permission |
| 6pm | licence "does not include … any collection or use of any product listings, descriptions, images, or prices" | open; rich embedded JSON | Excluded by terms |
| Nordstrom, Nordstrom Rack, Dillard's, Belk | no readable terms page found (likely loaded by script) | open, no protection seen | Unknown: owner to read the terms by hand before any request |
| **Dooney & Bourke, ILoveDooney** (live) | "(i) to spam, phish, pharm, pretext, spider, crawl, or scrape" is prohibited (confirmed by hand) | open | **Terms prohibit what PursePrice does today** |
| **Vera Bradley** (live) | "You may not access our services through robots, scraping tools or similar data-gathering or extraction methods." | open | **Terms prohibit** |
| **Brahmin** (live) | "You agree you will not … use data mining, robots, or similar data gathering and extraction tools" | open | **Terms prohibit** |
| **Tory Burch** (live) | only a short content-terms page was readable; full terms not found | open | Unverified: owner to check |
| Longchamp (built, not live) | no readable terms page found | open | Unverified: owner to check |

Note: the first run of this probe missed 6pm's clause and requested its sale page once; the probe was fixed before the run above. Michael Kors pages were fetched once during exploration, before its terms were read.

## Probe output

| Store | HTTP | Size | Bot protection | Terms | Products | JSON-LD | Embedded JSON | Regular price | Sale price | Color / SKU | Pagination (robots) | Recommended approach |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Coach (sale) | not requested | – | Akamai | unreadable | – | – | – | – | – | – | – | Not requested: terms couldn't be checked (home page returned 403, Akamai). |
| Coach Outlet (clearance) | not requested | – | Akamai | unreadable | – | – | – | – | – | – | – | Not requested: terms couldn't be checked (home page returned 403, Akamai). |
| Coach Outlet (bags) | not requested | – | Akamai | unreadable | – | – | – | – | – | – | – | Not requested: terms couldn't be checked (home page returned 403, Akamai). |
| Kate Spade (sale) | not requested | – | Akamai | unreadable | – | – | – | – | – | – | – | Not requested: terms couldn't be checked (home page returned 403, Akamai). |
| Michael Kors (sale handbags) | not requested | – | none seen | prohibits | – | – | – | – | – | – | – | Not requested: the site's terms prohibit automated access (clause quoted). Needs the owner's review, permission, or an affiliate feed. |
| Nordstrom Rack (clearance handbags) | not requested | – | none seen | unreadable | – | – | – | – | – | – | – | Not requested: terms couldn't be checked (no readable terms-of-use page found (4 tried; it may load by script)). |
| Nordstrom (sale handbags) | not requested | – | none seen | unreadable | – | – | – | – | – | – | – | Not requested: terms couldn't be checked (no readable terms-of-use page found (4 tried; it may load by script)). |
| Dillard's (sale handbags) | not requested | – | none seen | unreadable | – | – | – | – | – | – | – | Not requested: terms couldn't be checked (no readable terms-of-use page found (4 tried; it may load by script)). |
| 6pm (handbags on sale) | not requested | – | none seen | prohibits | – | – | – | – | – | – | – | Not requested: the site's terms prohibit automated access (clause quoted). Needs the owner's review, permission, or an affiliate feed. |
| Belk (Michael Kors clearance) | not requested | – | none seen | unreadable | – | – | – | – | – | – | – | Not requested: terms couldn't be checked (no readable terms-of-use page found (4 tried; it may load by script)). |
| Dooney & Bourke (live) | not requested | – | none seen | prohibits | – | – | – | – | – | – | – | Not requested: the site's terms prohibit automated access (clause quoted). Needs the owner's review, permission, or an affiliate feed. |
| ILoveDooney (live) | not requested | – | none seen | prohibits | – | – | – | – | – | – | – | Not requested: the site's terms prohibit automated access (clause quoted). Needs the owner's review, permission, or an affiliate feed. |
| Vera Bradley (live) | not requested | – | none seen | prohibits | – | – | – | – | – | – | – | Not requested: the site's terms prohibit automated access (clause quoted). Needs the owner's review, permission, or an affiliate feed. |
| Brahmin (live) | not requested | – | none seen | prohibits | – | – | – | – | – | – | – | Not requested: the site's terms prohibit automated access (clause quoted). Needs the owner's review, permission, or an affiliate feed. |
| Tory Burch (live) | 200 | 1620 KB | none seen | silent | JSON-LD products: 48, JSON-LD list items: 2, product tiles (data ids): 30 | 48 products, 48 priced | Next.js flight data, window state | struck-through price in HTML | price | color, swatch markup | – | HTML tile parser: struck-through regular price in markup; no allowed pagination seen (first page only, or narrow by category). |
| Longchamp (built, not live) | not requested | – | none seen | unreadable | – | – | – | – | – | – | – | Not requested: terms couldn't be checked (no readable terms-of-use page found (4 tried; it may load by script)). |

## Terms clauses

- **Coach** (unreadable): no terms page read
  - “home page returned 403”
- **Coach Outlet** (unreadable): no terms page read
  - “home page returned 403”
- **Coach Outlet** (unreadable): no terms page read
  - “home page returned 403”
- **Kate Spade** (unreadable): no terms page read
  - “home page returned 403”
- **Michael Kors** (prohibits): https://www.michaelkors.com/info/terms-conditions.html
  - “Rules of Conduct. While accessing or using the Sites, the Site Content and the various other features available on the Sites (such as the Forums, as defined below), you warrant and agree that you shall not:     violate any law, rule or regulation;    violate the security of the Sites, or obtain or attempt to gain unauthorized access to the Sites, Site Content, computer systems or networks connected to any server associated with the Sites or the Site Content;   impersonate any person or entity, w”
  - “We may, in our sole discretion, insist that any link to a Site be discontinued, and we may revoke your right to link to the Sites. The framing, mirroring, scraping or data-mining of the Sites or any of the Site Content in any form and by any means is strictly prohibited.    13.”
- **Nordstrom Rack** (unreadable): no terms page read
  - “no readable terms-of-use page found (4 tried; it may load by script)”
- **Nordstrom** (unreadable): no terms page read
  - “no readable terms-of-use page found (4 tried; it may load by script)”
- **Dillard's** (unreadable): no terms page read
  - “no readable terms-of-use page found (4 tried; it may load by script)”
- **6pm** (prohibits): https://www.6pm.com/c/terms-of-use
  - “For 6pm.com specifically, the license to access 6pm.com is solely for the purpose of shopping for items for personal use sold on 6pm.com and not for any commercial use or use on behalf of any third party, except as explicitly permitted by us in advance and in our sole discretion. The license granted herein does not include: any resale or commercial use of any 6pm Service, or its contents; any collection or use of any product listings, descriptions, images, or prices; any derivative use of any 6p”
- **Belk** (unreadable): no terms page read
  - “no readable terms-of-use page found (4 tried; it may load by script)”
- **Dooney & Bourke** (prohibits): https://www.dooney.com/pages/terms-of-service
  - “In addition, subsequent events or changes in circumstances may cause existing information on this Web Site to become inaccurate or incomplete. You are prohibited from using the Web Site or its Content: (a) for any unlawful purpose; (b) to solicit others to perform or participate in any unlawful acts; (c) to violate any international, federal, or state regulations, rules, laws, or local ordinances; (d) to infringe upon or violate our intellectual property rights or the intellectual property right”
- **ILoveDooney** (prohibits): https://www.ilovedooney.com/pages/terms-of-service
  - “In addition, subsequent events or changes in circumstances may cause existing information on this Web Site to become inaccurate or incomplete. You are prohibited from using the Web Site or its Content: (a) for any unlawful purpose; (b) to solicit others to perform or participate in any unlawful acts; (c) to violate any international, federal, or state regulations, rules, laws, or local ordinances; (d) to infringe upon or violate our intellectual property rights or the intellectual property right”
- **Vera Bradley** (prohibits): https://verabradley.com/pages/terms-of-use
  - “You acknowledge and agree that our websites and services may contain content or features (“service content”) that are protected by copyright, patent, trademark, trade secret or other proprietary rights and laws. Except as expressly authorized by Vera Bradley , you agree not to modify, copy, frame, scrape, rent, lease, loan, sell, distribute or create derivative works based on our services or any service content, in whole or in part, except that the foregoing does not apply to your own feedback t”
  - “Except as expressly authorized by Vera Bradley , you agree not to modify, copy, frame, scrape, rent, lease, loan, sell, distribute or create derivative works based on our services or any service content, in whole or in part, except that the foregoing does not apply to your own feedback that you legally upload to our services. You may not access our services through robots, scraping tools or similar data-gathering or extraction methods.”
- **Brahmin** (prohibits): https://brahmin.com/pages/terms-of-use
  - “You agree you will not use this Site or its contents for resale or commercial use without Brahmin's express written consent. You agree you will not: (i) copy, reproduce, make derivative works, distribute copies, perform or display the contents of the Site, including trademarks, logos, product listings, descriptions, prices, photographs, images or video content; (ii) download or copy of account information other than your own; (iii) use data mining, robots, or similar data gathering and extractio”
- **Tory Burch** (silent): https://www.toryburch.com/en-us/client-services/exclusions-details-welcome/
- **Longchamp** (unreadable): no terms page read
  - “no readable terms-of-use page found (4 tried; it may load by script)”

## AI-crawler rules (recorded only; they don't apply to PursePriceBot)

- Coach (sale): ChatGPT-User (partial), GPTBot (partial), PerplexityBot (partial), Claude-User (partial), ClaudeBot (partial), OAI-SearchBot (partial)
- Coach Outlet (clearance): ChatGPT-User (partial), GPTBot (partial), PerplexityBot (partial), Claude-User (partial), ClaudeBot (partial), OAI-SearchBot (partial)
- Coach Outlet (bags): ChatGPT-User (partial), GPTBot (partial), PerplexityBot (partial), Claude-User (partial), ClaudeBot (partial), OAI-SearchBot (partial)
- Kate Spade (sale): ChatGPT-User (partial), GPTBot (partial), PerplexityBot (partial), Claude-User (partial), ClaudeBot (partial), OAI-SearchBot (partial)
- Nordstrom Rack (clearance handbags): meta-externalagent/1.1 (partial)
- Nordstrom (sale handbags): meta-externalagent/1.1 (partial)
- Dooney & Bourke (live): GPTBot (partial), Google-Extended (partial), PerplexityBot (partial), OAI-SearchBot (partial), ClaudeBot (partial)
- ILoveDooney (live): GPTBot (partial), Google-Extended (partial), PerplexityBot (partial), OAI-SearchBot (partial), ClaudeBot (partial)
- Brahmin (live): GPTBot (blocks everything), ClaudeBot (blocks everything)
- Longchamp (built, not live): Google-Extended (partial), GPTBot (partial), ChatGPT-User (partial), OpenAI (partial), OAI-SearchBot (partial), ClaudeBot (partial)

