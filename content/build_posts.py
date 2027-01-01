"""Source of truth for the launch calendar. Writes content/posts/*.yaml,
content/evergreen/*.yaml and content/calendar.csv.

Every material claim lists its sources (url, checked date, kind, evidence).
Anything not yet verified goes in verification_gaps, which blocks scheduling
until someone resolves it; the pipeline then uses an evergreen post instead.
"""
from __future__ import annotations

import csv
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
C = "2026-12-02"  # date checked


def src(url, kind, evidence, checked=C):
    return {"url": url, "checked": checked, "kind": kind, "evidence": evidence}


S = {
    "ams_qa": src("https://www.ams.usda.gov/publications/qa-shell-eggs", "standard",
                  "USDA AMS shell egg Q&A: cage-free hens roam vertically and horizontally in indoor barns; "
                  "free-range adds outdoor access; pack date is day of year (001 = Jan 1); shell color does not affect quality"),
    "usda_blog": src("https://www.usda.gov/media/blog/2016/09/13/usda-graded-cage-free-eggs-all-theyre-cracked-be",
                     "standard", "USDA blog: free-range hens have continuous access to the outdoors during the laying cycle"),
    "fr_2024": src("https://govinfo.gov/content/pkg/FR-2024-09-10/pdf/2024-19696.pdf", "standard",
                   "FSIS 2024 notice: will not codify animal-raising claim definitions; no fixed free-range/pasture rule"),
    "ch_pasture": src("https://certifiedhumane.org/?p=151", "standard",
                      "Certified Humane pasture raised: 2.5 acres per 1,000 birds, rotated"),
    "ch_truth": src("https://certifiedhumane.org/truth-in-labeling/", "standard",
                    "Certified Humane: 108 sq ft per bird requirement for pasture raised (legacy page, modified 2025-09-30)"),
    "org_req": src("https://www.ams.usda.gov/sites/default/files/media/Organic%20Livestock%20Requirements.pdf",
                   "standard", "USDA organic livestock: 100% organic feed, no antibiotics, year-round outdoor access"),
    "olps_fr": src("https://www.govinfo.gov/content/pkg/FR-2023-11-02/html/2023-23726.htm", "standard",
                   "OLPS final rule published 2023-11-02, effective 2024-01-02; layer operations certified before 2025 "
                   "have until 2029-01-02 for outdoor space rules"),
    "olps_fact": src("https://www.ams.usda.gov/sites/default/files/media/OLPS_Fact_Sheet.pdf", "standard",
                     "OLPS fact sheet: poultry must have year-round outdoor access; porches don't count as outdoors"),
    "fsis_eggs": src("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/eggs/shell-eggs-farm-table",
                     "standard", "FSIS: breed of hen determines shell color; nutrient levels not significantly different "
                     "in white and brown eggs; if dated, sell-by/exp max 30 days after pack date"),
    "fsis_terms": src("https://www.fsis.usda.gov/es/node/3311", "standard",
                      "FSIS labeling terms: natural = no artificial ingredient or added color, minimally processed"),
    "nist": src("https://www.nist.gov/document/2026-hb-130-section-iv-c", "standard",
                "NIST Handbook 130 (2026) uniform unit pricing: unit price per standard measure to compare sizes/brands; "
                "applies where stores provide unit pricing"),
    "fsis_grass": src("https://www.govinfo.gov/content/pkg/FR-2019-12-27/pdf/2019-27845.pdf", "standard",
                      "FSIS 2019 guideline: grass fed = only grass or forage after weaning"),
    "sec_vital": src("https://www.sec.gov/Archives/edgar/data/1579733/000095017025028365/0000950170-25-028365-index.htm",
                     "standard", "Vital Farms SEC filing: headquarters 3601 S Congress Ave, Austin TX"),
    "sfc": src("https://sustainablefoodcenter.org/farmers-market", "market_organizer",
               "SFC: from Sat Dec 5, 2026 one market, Saturdays 9am-1pm, Toney Burger Center, 3200 Jones Rd"),
    "tfm_mueller": src("https://texasfarmersmarket.org/mueller", "market_organizer",
                       "TFM at Mueller: Sundays 10am-2pm, 2006 Philomena St, year-round"),
    "tfm_bell": src("https://texasfarmersmarket.org/bell/", "market_organizer",
                    "TFM at Bell: Saturdays 9am-1pm, 200 S Bell Blvd, Cedar Park"),
    "barton": src("https://bartoncreekfarmersmarket.org", "market_organizer",
                  "Barton Creek Farmers Market: Saturdays 9am-1pm, 2901 S Capital of Texas Hwy"),
    "richardson": src("https://richardsonfarms.com/order-form/", "farm_storefront",
                      "Richardson Farms eggs $8.00/dozen, 1-6 dozen, order by Friday noon, Saturday pickup at Barton "
                      "Creek market, Wolf Ranch Georgetown, or Rockdale farm store; no minimum or fee listed"),
    "shirttail": src("https://shirttailcreekfarm.com/collections/eggs-new-menu", "farm_storefront",
                     "Shirttail Creek Farm eggs $9.75/dozen, pickup only; organizer page: preorder by Friday 3pm "
                     "for Sunday Mueller pickup"),
}


def heb(q, evidence):
    return src("https://www.heb.com/search?q=" + q, "retailer_listing",
               "H-E-B SoCo (Austin) online listing, logged out, 2026-12-02 18:37 CT: " + evidence)


HEB_PASTURE = heb("pasture%20raised%20eggs", "Central Market Pasture Raised 12ct $5.98, 18ct $8.87; Vital Farms "
                  "Pasture Raised 12ct $6.57 (reg $7.46), 18ct $9.67 (reg $11.14); Vital Farms Organic Pasture "
                  "Raised 12ct $9.49; Central Market Organic Pasture Raised 12ct $6.98")
HEB_CAGEFREE = heb("cage%20free%20large%20eggs", "H-E-B Grade AA Cage Free Large White 12ct $2.86, 18ct $4.29; "
                   "H-E-B Grade AA Cage Free Large Brown 12ct $2.66")
HEB_BASIC = heb("H-E-B%20grade%20a%20large%20eggs", "Hill Country Fare Grade A Large White 12ct $1.67")

FOLLOW = "Follow @realgroceries for Austin grocery prices."

SERIES = {
    "label_breakdown": "LABEL BREAKDOWN", "smart_tip": "SMART GROCERY TIP", "ask_austin": "ASK AUSTIN",
    "farm_price": "IS IT CHEAPER FROM THE FARM?", "how_raised": "HOW IT WAS RAISED",
    "shop_austin": "SHOP AUSTIN THIS WEEKEND", "evergreen": "GROCERY BASICS", "better_swaps": "BETTER SWAPS",
}


def H(style, say, screen=None):
    return {"style": style, "say": say, "screen": screen or say}


def claim(cid, text, ctype, *sources):
    return {"id": cid, "text": text, "type": ctype, "sources": list(sources)}


POSTS: list[dict] = []
EVERGREEN: list[dict] = []
RETIRED: list[dict] = []  # kept for tests in content/retired/, never scheduled


def post(**kw):
    kw.setdefault("series_label", SERIES[kw["series"]])
    kw.setdefault("requires_footage_approval", False)
    kw.setdefault("verification_gaps", [])
    kw.setdefault("hashtags", ["#austin", "#atx", "#austinfood", "#groceryshopping"])
    (RETIRED if kw.pop("retired", False) else EVERGREEN if kw.get("evergreen") else POSTS).append(kw)


# =========================================================== WEEK 1
post(id="d01a-egg-labels", day=1, slot="A", format="reel", series="label_breakdown",
     topic="Cage-free, free-range, pasture-raised and organic eggs",
     hooks=[H("myth", "Cage-free doesn't mean the hens went outside.", "Cage-free doesn't mean outside"),
            H("number", "Four egg labels. Four very different promises.", "4 egg labels, 4 different promises"),
            H("local", "Standing at the egg wall in Austin? Here's what the labels mean.", "Reading the Austin egg wall")],
     chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "What each egg label tells you", "eggs": ["cream", "butter", "cream"]},
         {"visual": "fact", "kicker": "Cage-free", "screen": "Indoors, room to move",
          "sub": "USDA: hens roam inside the barn. No outdoor access required.",
          "say": "Cage-free means hens can move around inside a barn. USDA doesn't require any time outdoors."},
         {"visual": "fact", "kicker": "Free-range", "screen": "Cage-free plus outdoor access",
          "sub": "USDA sets no minimum time or space outside.",
          "say": "Free-range adds access to the outdoors. USDA sets no minimum for how much space or time."},
         {"visual": "fact", "kicker": "Pasture-raised", "screen": "No USDA definition",
          "sub": "Certified Humane's standard: 108 sq ft of rotated pasture per bird.",
          "say": "Pasture-raised has no USDA definition, so look for a certifier. Certified Humane requires about 108 square feet of pasture per bird."},
         {"visual": "fact", "kicker": "Organic", "screen": "Organic feed. No antibiotics. Outdoor access.",
          "say": "Organic means organic feed, no antibiotics, and outdoor access all year."},
         {"visual": "list", "screen": "Still worth asking", "items": [
             {"mark": "q", "text": "Which certifier is on the carton?"},
             {"mark": "q", "text": "How much time do hens spend outside?"},
             {"mark": "q", "text": "What does 'outdoors' look like there?"}],
          "say": "Still worth asking: which certifier, and what outdoors actually looks like."},
         {"visual": "cta", "screen": "Save this for your next egg run", "sub": FOLLOW,
          "say": "Save this for your next egg run, and follow for Austin prices."}],
     caption="Four egg labels, four different promises.\n\nCage-free: hens move freely inside a barn.\n"
             "Free-range: cage-free plus outdoor access. USDA sets no minimum time or space.\n"
             "Pasture-raised: no USDA definition. Certified Humane's standard is 108 sq ft of rotated pasture per bird.\n"
             "Organic: organic feed, no antibiotics, year-round outdoor access.",
     cta="Save this for your next egg run.",
     first_comment="Sources: USDA AMS shell egg Q&A (ams.usda.gov/publications/qa-shell-eggs), USDA blog on cage-free "
                   "and free-range, Certified Humane pasture-raised standard (certifiedhumane.org), USDA organic livestock "
                   "requirements (ams.usda.gov). Checked Dec 2, 2026.",
     claims=[claim("cagefree", "Cage-free hens roam indoors; no outdoor access required", "definition", S["ams_qa"]),
             claim("freerange", "Free-range adds outdoor access; USDA sets no minimum", "definition", S["ams_qa"], S["usda_blog"], S["fr_2024"]),
             claim("pasture", "Pasture-raised has no USDA definition; Certified Humane requires 108 sq ft per bird, rotated",
                   "definition", S["fr_2024"], S["ch_pasture"], S["ch_truth"]),
             claim("organic", "Organic: organic feed, no antibiotics, year-round outdoor access", "definition", S["org_req"], S["olps_fact"])],
     sample=True)

post(id="d01b-carton-size-math", day=1, slot="B", format="carousel", series="smart_tip",
     topic="Does a bigger egg carton save money? H-E-B SoCo prices",
     hooks=[H("number", "Bigger carton saved me 7 cents a dozen"),
            H("question", "Is the 18-pack of eggs actually cheaper?"),
            H("local", "Austin egg math: 12 vs 18 at H-E-B")],
     chosen_hook=1,
     slides=[
         {"type": "cover", "title": "", "sub": "We checked egg prices at H-E-B SoCo on Dec 2"},
         {"type": "compare", "title": "Central Market pasture-raised",
          "cards": [{"label": "12 ct · $5.98", "price": "$5.98", },
                    {"label": "18 ct · $8.87", "price": "$5.91", "hi": True}],
          "body": "The 18-pack saves 7 cents per dozen.",
          "source": "H-E-B SoCo, Austin · heb.com listing · checked Dec 2, 2026"},
         {"type": "compare", "title": "Vital Farms pasture-raised, regular price",
          "cards": [{"label": "12 ct · $7.46", "price": "$7.46", },
                    {"label": "18 ct · $11.14", "price": "$7.43", "hi": True}],
          "body": "3 cents per dozen. Both were on a price cut that day ($6.57 and $9.67), so check the sale tag too.",
          "source": "H-E-B SoCo, Austin · heb.com listing · checked Dec 2, 2026"},
         {"type": "compare", "title": "H-E-B cage-free large white",
          "cards": [{"label": "12 ct · $2.86", "price": "$2.86", },
                    {"label": "18 ct · $4.29", "price": "$2.86", }],
          "body": "Zero savings. Same price per egg.",
          "source": "H-E-B SoCo, Austin · heb.com listing · checked Dec 2, 2026"},
         {"type": "text", "title": "The label changed the price more than the size",
          "body": "Same store, per dozen: $2.86 for H-E-B cage-free white vs $5.98 for Central Market pasture-raised. "
                  "Carton size moved the price 0 to 7 cents. The label tier moved it about $3."},
         {"type": "list", "title": "Before you pay more for eggs, check", "items": [
             {"text": "The unit price on the shelf tag (per count)"},
             {"text": "Whether the lower price is a temporary price cut"},
             {"text": "Egg size: large vs extra large"},
             {"text": "Which label and certifier you're paying for"}]},
         {"type": "cta", "title": "Which Austin store should we price-check next?",
          "body": "Comment the store. We'll post what we find."}],
     caption="We compared 12 vs 18 egg cartons at H-E-B SoCo (online prices, checked Dec 2, 2026).\n\n"
             "Central Market pasture-raised: 7¢ per dozen cheaper in the 18 ct.\n"
             "Vital Farms pasture-raised (regular price): 3¢.\nH-E-B cage-free white: 0¢.\n\n"
             "Prices change and vary by store. Online listings don't confirm shelf stock.",
     cta="Comment the Austin store we should price-check next.",
     claims=[claim("cm", "Central Market pasture-raised 12ct $5.98, 18ct $8.87 ($5.91/doz)", "price", HEB_PASTURE),
             claim("vital", "Vital Farms pasture-raised reg $7.46 (12) and $11.14 (18); price cut $6.57/$9.67", "price", HEB_PASTURE),
             claim("hebcf", "H-E-B cage-free large white 12ct $2.86, 18ct $4.29", "price", HEB_CAGEFREE),
             claim("unit", "Unit price lets you compare across package sizes", "definition", S["nist"])],
     sample=True)

post(id="d02a-unit-price-tag", day=2, slot="A", format="reel", series="smart_tip",
     topic="The shelf-tag unit price, shown with H-E-B egg prices",
     hooks=[H("number", "Same store. Eggs from 14 cents to 79 cents each.", "14¢ to 79¢ per egg"),
            H("warning", "Stop comparing grocery prices by the sticker.", "Stop comparing by the sticker"),
            H("question", "Which number on the price tag actually matters?", "Which number on the tag matters?")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Read the small number on the tag"},
         {"visual": "fact", "kicker": "Unit price", "screen": "Price per egg, ounce or pound",
          "sub": "It's how you compare different sizes and brands.",
          "say": "The small number on the shelf tag is the unit price. It lets you compare different sizes and brands."},
         {"visual": "bars", "screen": "Price per egg, H-E-B SoCo", "data": [
             {"label": "Hill Country Fare large white", "value": 0.14, "display": "14¢"},
             {"label": "H-E-B cage-free large white", "value": 0.24, "display": "24¢"},
             {"label": "Central Market pasture-raised, 18 ct", "value": 0.49, "display": "49¢"},
             {"label": "Vital Farms organic pasture-raised", "value": 0.79, "display": "79¢", "hi": True}],
          "source": "heb.com listings, H-E-B SoCo, Austin, checked Dec 2, 2026",
          "say": "At one Austin H-E-B, eggs ran from 14 cents to 79 cents each."},
         {"visual": "fact", "screen": "Compare per egg, then decide what the label is worth to you",
          "say": "Compare per egg first. Then decide what the label is worth to you."},
         {"visual": "cta", "screen": "Follow for weekly Austin price checks", "sub": FOLLOW,
          "say": "Follow for weekly Austin price checks."}],
     caption="The unit price on the shelf tag is the fastest way to compare.\n\nAt H-E-B SoCo (online, Dec 2, 2026): "
             "14¢ per egg for Hill Country Fare large white up to 79¢ for Vital Farms organic pasture-raised.",
     cta="Follow for weekly Austin price checks.",
     claims=[claim("unit", "Unit price compares sizes and brands", "definition", S["nist"]),
             claim("range", "14¢ (Hill Country Fare 12ct $1.67) to 79¢ (Vital Farms organic pasture 12ct $9.49)", "price",
                   HEB_BASIC, HEB_PASTURE, HEB_CAGEFREE)])

post(id="d02b-ask-which-store", day=2, slot="B", format="carousel", series="ask_austin",
     topic="Which Austin store should we price-check next?",
     hooks=[H("question", "Which Austin store should we price-check next?"),
            H("local", "Austin, pick our next grocery price check"),
            H("number", "1 store down. Where next, Austin?")],
     slides=[
         {"type": "cover", "title": "", "sub": "We started with eggs at H-E-B SoCo"},
         {"type": "text", "title": "What we're tracking",
          "body": "Price per dozen or per pound, the store and the date we checked. No guesses."},
         {"type": "list", "title": "Vote in the comments", "items": [
             {"mark": "q", "text": "Another H-E-B (tell us which one)"},
             {"mark": "q", "text": "Central Market, Whole Foods, Sprouts or Trader Joe's"},
             {"mark": "q", "text": "Costco or another warehouse store"},
             {"mark": "q", "text": "A farmers market or a farm stand"}]},
         {"type": "cta", "title": "Comment one store and one item", "body": "Most-requested pair gets checked first."}],
     caption="Austin, where should we check prices next? Tell us the store and the item you buy every week.",
     cta="Comment one store and one item.",
     claims=[claim("started", "We checked egg prices at H-E-B SoCo on Dec 2, 2026", "general", HEB_PASTURE)])

post(id="d03a-free-range", evergreen=True, priority=5, day=3, slot="A", format="reel", series="label_breakdown",
     topic="What free-range means under USDA",
     hooks=[H("myth", "Free-range eggs have no minimum time outside.", "Free-range has no minimum time outside"),
            H("question", "How long are free-range hens actually outside?", "How long are free-range hens outside?"),
            H("warning", "Paying extra for free-range? Read this first.", "Paying extra for free-range?")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "What USDA requires, and what it doesn't"},
         {"visual": "fact", "kicker": "USDA says", "screen": "Cage-free, plus access to the outdoors",
          "say": "For USDA-graded eggs, free-range means cage-free hens with access to the outdoors during the laying cycle."},
         {"visual": "fact", "kicker": "USDA doesn't say", "screen": "How much space. How much time.",
          "say": "USDA doesn't set how much outdoor space or how much time."},
         {"visual": "list", "screen": "Ask the seller", "items": [
             {"mark": "q", "text": "How big is the outdoor area?"},
             {"mark": "q", "text": "Is there shade and cover outside?"},
             {"mark": "q", "text": "Is a third party auditing it?"}],
          "say": "So ask: how big is the outdoor area, is there cover, and who audits it?"},
         {"visual": "cta", "screen": "Send this to whoever buys the eggs", "sub": FOLLOW,
          "say": "Send this to whoever buys the eggs at your house."}],
     caption="Free-range = cage-free + outdoor access during the laying cycle (USDA). USDA sets no minimum outdoor space "
             "or time, so a third-party certifier tells you more than the word alone.",
     cta="Send this to whoever buys the eggs.",
     first_comment="Sources: USDA AMS shell egg Q&A; USDA blog on cage-free and free-range; FSIS Federal Register notice, "
                   "Sept 10, 2024. Checked Dec 2, 2026.",
     claims=[claim("fr", "Free-range = cage-free + outdoor access during laying cycle", "definition", S["ams_qa"], S["usda_blog"]),
             claim("nomin", "No USDA minimum outdoor space or time", "definition", S["fr_2024"], S["ams_qa"])])

post(id="d03b-egg-cheat-sheet", day=27, slot="B", format="carousel", series="label_breakdown",
     topic="Egg label cheat sheet",
     hooks=[H("number", "The egg label cheat sheet (save it)"),
            H("question", "Which egg label means what?"),
            H("local", "Austin egg aisle cheat sheet")],
     slides=[
         {"type": "cover", "title": "", "sub": "5 labels in one swipe"},
         {"type": "text", "title": "Cage-free", "body": "Hens roam vertically and horizontally inside a barn. No outdoor requirement.",
          "source": "USDA AMS shell egg Q&A"},
         {"type": "text", "title": "Free-range", "body": "Cage-free plus outdoor access during the laying cycle. No set minimum time or space.",
          "source": "USDA AMS; USDA blog"},
         {"type": "text", "title": "Pasture-raised", "body": "No USDA definition. Certified Humane's version: 2.5 acres per 1,000 birds (about 108 sq ft each), rotated.",
          "source": "FSIS 2024 notice; certifiedhumane.org"},
         {"type": "text", "title": "USDA Organic", "body": "Organic feed, no antibiotics, year-round outdoor access. Porches don't count as outdoors.",
          "source": "USDA AMS organic livestock requirements; OLPS fact sheet"},
         {"type": "text", "title": "Brown vs white", "body": "The hen's breed sets shell color. Nutrients aren't significantly different.",
          "source": "USDA FSIS shell eggs from farm to table"},
         {"type": "cta", "title": "Save this for your next grocery run", "body": FOLLOW}],
     caption="Save this before your next egg run. Sources on each slide; checked Dec 2, 2026.",
     cta="Save this for your next grocery run.",
     claims=[claim("cf", "cage-free definition", "definition", S["ams_qa"]),
             claim("fr", "free-range definition", "definition", S["ams_qa"], S["usda_blog"]),
             claim("pr", "pasture-raised: no USDA def; CH standard", "definition", S["fr_2024"], S["ch_pasture"], S["ch_truth"]),
             claim("org", "organic layer rules", "definition", S["org_req"], S["olps_fact"]),
             claim("color", "shell color from breed; nutrients not significantly different", "health", S["fsis_eggs"])])

post(id="d04a-egg-price-range", day=17, slot="A",
     verification_gaps=["Re-check prices on the store sites within 7 days of posting (last checked more than 7 days before this date)"], format="reel", series="smart_tip",
     topic="Twelve eggs, one Austin store: $1.67 to $9.49",
     hooks=[H("number", "Twelve eggs at one Austin store: $1.67 to $9.49.", "12 eggs: $1.67 to $9.49"),
            H("question", "Why do a dozen eggs cost $1.67 or $9.49?", "$1.67 or $9.49?"),
            H("local", "We priced the whole egg wall at an Austin H-E-B.", "We priced the egg wall")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Same store. Same day. Per dozen."},
         {"visual": "bars", "screen": "Per dozen, H-E-B SoCo", "data": [
             {"label": "Hill Country Fare large white", "value": 1.67},
             {"label": "H-E-B cage-free large white", "value": 2.86},
             {"label": "Central Market pasture-raised", "value": 5.98},
             {"label": "Vital Farms pasture-raised (reg.)", "value": 7.46},
             {"label": "Vital Farms organic pasture-raised", "value": 9.49, "hi": True}],
          "source": "heb.com listings, H-E-B SoCo, Austin, checked Dec 2, 2026",
          "say": "At one Austin H-E-B, a dozen large eggs ranged from a dollar sixty-seven to nine forty-nine."},
         {"visual": "fact", "screen": "Most of the gap is the label", "sub": "Cage-free, pasture-raised, organic, brand.",
          "say": "Most of that gap is the label: cage-free, pasture-raised, organic, and the brand."},
         {"visual": "cta", "screen": "Which dozen do you buy?", "sub": "Tell us in the comments",
          "say": "Which dozen do you buy? Tell us in the comments."}],
     caption="One Austin H-E-B, one day, per dozen (online prices, SoCo store, Dec 2, 2026): $1.67 to $9.49.",
     cta="Comment which dozen you buy.",
     claims=[claim("range", "Per dozen $1.67 to $9.49 at H-E-B SoCo", "price", HEB_BASIC, HEB_CAGEFREE, HEB_PASTURE)])

post(id="d04b-ask-buy-from-farm", day=26, slot="B", format="carousel", series="ask_austin",
     topic="What's the one grocery you'd buy directly from a farm?",
     hooks=[H("question", "What's one grocery you'd buy straight from a farm?"),
            H("local", "Austin: which grocery should come from a farm?"),
            H("number", "One item. Straight from a Texas farm. Which?")],
     slides=[
         {"type": "cover", "title": "", "sub": "We're mapping local options around Austin"},
         {"type": "list", "title": "Some Austin-area markets list vendors selling", "items": [
             {"text": "Eggs"}, {"text": "Beef, pork and lamb"}, {"text": "Seasonal vegetables"}, {"text": "Goat milk products"}],
          "source": "Vendor lists: texasfarmersmarket.org, bartoncreekfarmersmarket.org (checked Dec 2, 2026)"},
         {"type": "cta", "title": "Comment the one item you'd buy direct", "body": "We'll find who sells it and what it costs."}],
     caption="If you could buy one grocery straight from a farm near Austin, what would it be?",
     cta="Comment the one item.",
     claims=[claim("vendors", "Austin-area market organizers list vendors selling eggs, meat, vegetables, goat milk",
                   "general", S["tfm_mueller"], S["barton"])])

post(id="d05a-organic-eggs", evergreen=True, priority=5, day=5, slot="A", format="reel", series="label_breakdown",
     topic="What the USDA Organic seal requires for eggs",
     hooks=[H("number", "Three things the organic seal requires for eggs.", "3 things organic eggs require"),
            H("myth", "Organic eggs aren't just about the feed.", "Organic isn't just the feed"),
            H("question", "What are you paying for with organic eggs?", "What does organic buy you?")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "USDA Organic, for laying hens"},
         {"visual": "list", "screen": "The seal requires", "items": [
             {"text": "100% organic feed"}, {"text": "No antibiotics"}, {"text": "Year-round outdoor access"}],
          "say": "The USDA organic seal on eggs means organic feed, no antibiotics, and outdoor access all year."},
         {"visual": "fact", "kicker": "New rule", "screen": "Porches no longer count as outdoors",
          "sub": "Farms certified before 2025 have until Jan 2029 for the space rules.",
          "say": "Under USDA's newer rule, a covered porch no longer counts as outdoors. Older farms have until 2029 to meet the space rules."},
         {"visual": "cta", "screen": "Follow for the next label", "sub": FOLLOW,
          "say": "Follow for the next label breakdown."}],
     caption="USDA Organic eggs: organic feed, no antibiotics, year-round outdoor access. The Organic Livestock and Poultry "
             "Standards rule says porches don't count as outdoor space; layer farms certified before 2025 have until "
             "Jan 2, 2029 for the outdoor space requirements.",
     cta="Follow for the next label breakdown.",
     claims=[claim("org", "organic layer requirements", "definition", S["org_req"], S["olps_fact"]),
             claim("olps", "OLPS: porches not outdoors; 2029 compliance for pre-2025 layer farms", "definition",
                   S["olps_fr"], S["olps_fact"])])

post(id="d05b-five-checks", day=18, slot="B", format="carousel", series="smart_tip",
     topic="Five checks before paying more for eggs",
     hooks=[H("number", "5 checks before you pay more for eggs"),
            H("warning", "Don't pay the egg premium until you check this"),
            H("question", "Is the $9 dozen worth it?")],
     slides=[
         {"type": "cover", "title": "", "sub": "Save for the egg aisle"},
         {"type": "list", "title": "Check these", "items": [
             {"text": "Unit price per egg on the tag"},
             {"text": "The label: cage-free, free-range, pasture-raised, organic"},
             {"text": "A certifier name, not just a word"},
             {"text": "Sale end date on a price cut"},
             {"text": "Pack date (3-digit day of the year)"}]},
         {"type": "text", "title": "Brown eggs aren't a better tier",
          "body": "Shell color comes from the hen's breed. Nutrients aren't significantly different.",
          "source": "USDA FSIS"},
         {"type": "cta", "title": "Save this, then send it to your grocery person", "body": FOLLOW}],
     caption="Five things worth checking before you pay more for a dozen.",
     cta="Save this for the egg aisle.",
     claims=[claim("unit", "unit price comparison", "definition", S["nist"]),
             claim("pack", "pack date day-of-year", "definition", S["ams_qa"]),
             claim("color", "shell color", "health", S["fsis_eggs"])])

post(id="d06a-natural-label", day=16, slot="A", format="reel", series="label_breakdown",
     topic="'Natural' on meat and poultry",
     hooks=[H("myth", "'Natural' on meat is about ingredients, not the farm.", "'Natural' is about ingredients"),
            H("question", "What does 'natural' on a meat label mean?", "What does 'natural' mean?"),
            H("warning", "Don't pay extra for 'natural' until you know this.", "Before you pay for 'natural'")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "USDA's definition for meat and poultry"},
         {"visual": "list", "screen": "'Natural' means", "items": [
             {"text": "No artificial ingredients"}, {"text": "No added color"}, {"text": "Minimally processed"}],
          "say": "On meat and poultry, USDA says natural means no artificial ingredients, no added color, and minimal processing."},
         {"visual": "fact", "screen": "The definition covers ingredients and processing",
          "sub": "For how animals were raised, look for a separate claim or certifier.",
          "say": "That definition is about ingredients and processing. For how the animals were raised, look for a separate claim."},
         {"visual": "cta", "screen": "Which label should we break down next?", "sub": "Comment it",
          "say": "Which label should we break down next? Comment it."}],
     caption="USDA FSIS: 'natural' = no artificial ingredient or added color, minimally processed. The definition is about "
             "ingredients and processing. Raising claims (like grass-fed or free-range) are separate.",
     cta="Comment the label we should break down next.",
     claims=[claim("nat", "FSIS definition of natural", "definition", S["fsis_terms"])])

post(id="d06b-unit-tag-anatomy", day=19, slot="B", format="carousel", series="smart_tip",
     topic="How to read a shelf tag",
     hooks=[H("number", "3 numbers on a shelf tag. Only 1 compares."),
            H("question", "Which number on the shelf tag should you trust?"),
            H("warning", "The big price on the tag can mislead you")],
     slides=[
         {"type": "cover", "title": "", "sub": "A 30-second skill that saves money every week"},
         {"type": "text", "title": "Big number: what you pay",
          "body": "Useful at checkout. Useless for comparing a 12-pack to an 18-pack."},
         {"type": "text", "title": "Small number: unit price",
          "body": "Price per count, ounce or pound. This is the one to compare.", "source": "NIST Handbook 130, unit pricing"},
         {"type": "compare", "title": "Example from H-E-B SoCo, Dec 2",
          "cards": [{"label": "Vital Farms 12 ct (sale)", "price": "$0.55", "unit": "per egg"},
                    {"label": "Vital Farms 18 ct (sale)", "price": "$0.54", "unit": "per egg", "hi": True}],
          "source": "heb.com listing, H-E-B SoCo, checked Dec 2, 2026"},
         {"type": "cta", "title": "Save this and try it on your next trip", "body": FOLLOW}],
     caption="Compare the unit price, not the sticker price.",
     cta="Save this and try it on your next trip.",
     claims=[claim("unit", "unit price definition", "definition", S["nist"]),
             claim("vital", "Vital Farms sale 12ct $0.55/ct, 18ct $0.54/ct", "price", HEB_PASTURE)])

post(id="d07a-store-vs-name-brand", day=18, slot="A",
     verification_gaps=["Re-check prices on the store sites within 7 days of posting (last checked more than 7 days before this date)"], format="reel", series="smart_tip",
     topic="Store brand vs name brand pasture-raised eggs",
     hooks=[H("number", "Same label, $1.48 apart per dozen.", "Same label. $1.48 apart."),
            H("question", "Store-brand pasture-raised eggs or Vital Farms?", "Store brand or Vital Farms?"),
            H("local", "Vital Farms is based in Austin. Here's how its eggs price out.", "Austin's egg brand vs the store brand")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Pasture-raised, 12 large, H-E-B SoCo"},
         {"visual": "bars", "screen": "Per dozen, regular price", "data": [
             {"label": "Central Market pasture-raised", "value": 5.98},
             {"label": "Vital Farms pasture-raised", "value": 7.46, "hi": True}],
          "source": "heb.com listings, H-E-B SoCo, Austin, checked Dec 2, 2026. Vital Farms was on a price cut to $6.57.",
          "say": "Both say pasture-raised. At regular price, the store brand was a dollar forty-eight less per dozen."},
         {"visual": "fact", "screen": "Same word. Check whose standard is behind it.",
          "say": "Same word on both cartons. Check which certifier stands behind it."},
         {"visual": "cta", "screen": "Want us to compare their standards?", "sub": "Comment YES",
          "say": "Want us to compare their standards side by side? Comment yes."}],
     caption="Pasture-raised, 12 large, H-E-B SoCo (online, Dec 2, 2026): Central Market $5.98; Vital Farms $7.46 regular "
             "($6.57 on a price cut). Vital Farms is headquartered in Austin per its SEC filing.",
     cta="Comment YES for a side-by-side of their standards.",
     claims=[claim("prices", "CM $5.98 vs Vital $7.46 regular", "price", HEB_PASTURE),
             claim("hq", "Vital Farms HQ in Austin", "general", S["sec_vital"])])

post(id="d07b-austin-markets", day=28, slot="B", format="carousel", series="ask_austin",
     topic="Austin farmers markets this winter, and which one people use",
     hooks=[H("local", "Austin's farmers markets changed this month"),
            H("question", "Which Austin farmers market do you actually shop?"),
            H("number", "4 Austin-area farmers markets, one swipe")],
     chosen_hook=0,
     slides=[
         {"type": "cover", "title": "", "sub": "Days, hours and addresses, checked Dec 2, 2026"},
         {"type": "text", "title": "SFC Farmers' Market",
          "body": "From Dec 5: one combined market. Saturdays 9am to 1pm, Toney Burger Center, 3200 Jones Rd. Republic Square is no longer the spot.",
          "source": "sustainablefoodcenter.org/farmers-market"},
         {"type": "text", "title": "Texas Farmers' Market at Mueller",
          "body": "Sundays 10am to 2pm, 2006 Philomena St. Year-round.", "source": "texasfarmersmarket.org/mueller"},
         {"type": "text", "title": "Barton Creek Farmers Market",
          "body": "Saturdays 9am to 1pm, 2901 S Capital of Texas Hwy.", "source": "bartoncreekfarmersmarket.org"},
         {"type": "text", "title": "Texas Farmers' Market at Bell (Cedar Park)",
          "body": "Saturdays 9am to 1pm, 200 S Bell Blvd. This is the market that used to be at Lakeline.",
          "source": "texasfarmersmarket.org/bell"},
         {"type": "cta", "title": "Which one do you actually shop?", "body": "Comment the market and the one thing you always buy there."}],
     caption="Austin-area farmers markets, checked with each organizer on Dec 2, 2026. Hours can change for holidays and "
             "weather, so check the organizer before you go.",
     cta="Comment your market and the one thing you always buy.",
     claims=[claim("sfc", "SFC combined market from Dec 5, Sat 9-1 Toney Burger", "general", S["sfc"]),
             claim("mueller", "Mueller Sun 10-2", "general", S["tfm_mueller"]),
             claim("barton", "Barton Creek Sat 9-1", "general", S["barton"]),
             claim("bell", "TFM at Bell Sat 9-1, formerly Lakeline", "general", S["tfm_bell"])])

# =========================================================== WEEK 2
FARM_GAPS = ["Re-check H-E-B, Shirttail Creek and Richardson egg prices within 7 days of posting",
             "Confirm from each farm's own page how its hens are raised so the comparison is like for like"]

post(id="d08a-farm-eggs-cheaper", day=19, slot="A", format="reel", series="farm_price",
     topic="Pasture-raised eggs: grocery store vs market vendor vs farm direct",
     hooks=[H("question", "Are farm eggs cheaper than H-E-B? We checked.", "Are farm eggs cheaper?"),
            H("number", "$5.98, $8.00 or $9.75 for a dozen eggs?", "$5.98, $8.00 or $9.75?"),
            H("local", "Austin egg prices: store vs market vs farm.", "Store vs market vs farm")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Pasture-raised, per dozen, Austin"},
         {"visual": "bars", "screen": "Per dozen", "data": [
             {"label": "Central Market pasture-raised · H-E-B SoCo", "value": 5.98},
             {"label": "Richardson Farms · preorder, Sat pickup Barton Creek", "value": 8.00},
             {"label": "Shirttail Creek Farm · preorder, Sun pickup Mueller", "value": 9.75, "hi": True}],
          "source": "heb.com (H-E-B SoCo), richardsonfarms.com, shirttailcreekfarm.com, checked Dec 2, 2026",
          "say": "For a dozen eggs, the grocery store came in lowest at five ninety-eight. The farm preorders were eight dollars and nine seventy-five."},
         {"visual": "list", "screen": "What the farm price includes", "items": [
             {"text": "You know exactly which farm"}, {"text": "Order by the cutoff for weekend pickup"},
             {"mark": "q", "text": "Ask how the hens are raised"}],
          "say": "With the farm, you know exactly who raised them. You order by the cutoff and pick up on the weekend."},
         {"visual": "cta", "screen": "Would you pay more to buy direct?", "sub": "Comment yes or no, and why",
          "say": "Would you pay more to buy direct? Comment yes or no, and why."}],
     caption="Is it cheaper from the farm? Pasture-raised eggs, per dozen, checked Dec 2, 2026:\n"
             "H-E-B SoCo, Central Market pasture-raised: $5.98\nRichardson Farms preorder (Sat pickup at Barton Creek "
             "Farmers Market): $8.00\nShirttail Creek Farm preorder (Sun pickup at Mueller): $9.75\n\nThis time the store "
             "was cheapest.",
     cta="Comment yes or no: would you pay more to buy direct?",
     verification_gaps=FARM_GAPS,
     claims=[claim("heb", "CM pasture 12ct $5.98", "price", HEB_PASTURE),
             claim("rich", "Richardson $8.00/doz, pickup details", "price", S["richardson"]),
             claim("shirt", "Shirttail $9.75/doz, Mueller pickup", "price", S["shirttail"])])

post(id="d08b-farm-eggs-details", day=22, slot="B", format="carousel", series="farm_price",
     topic="How to buy pasture-raised eggs direct near Austin: who, where, when, cost",
     hooks=[H("local", "How to preorder farm eggs in Austin"),
            H("number", "2 Austin farm egg preorders, side by side"),
            H("question", "Where do you pick up farm eggs in Austin?")],
     slides=[
         {"type": "cover", "title": "", "sub": "Who sells, where to pick up, what it costs"},
         {"type": "compare", "title": "Per dozen, checked Dec 2",
          "cards": [{"label": "Richardson Farms", "price": "$8.00", "sub": "1 to 6 dozen"},
                    {"label": "Shirttail Creek Farm", "price": "$9.75", "sub": "pickup only"}],
          "source": "richardsonfarms.com/order-form; shirttailcreekfarm.com"},
         {"type": "text", "title": "Richardson Farms",
          "body": "Order by Friday noon. Pick up Saturday at Barton Creek Farmers Market, Wolf Ranch in Georgetown, or the Rockdale farm store. No minimum or fee listed."},
         {"type": "text", "title": "Shirttail Creek Farm",
          "body": "Preorder by Friday 3pm for Sunday pickup at Texas Farmers' Market at Mueller."},
         {"type": "text", "title": "Grocery store for comparison",
          "body": "Central Market pasture-raised, 12 ct: $5.98 at H-E-B SoCo (online)."},
         {"type": "cta", "title": "Want a weekly list like this for your side of town?", "body": "Tap the link in bio to get the free Austin guide."}],
     caption="Two farm egg preorders near Austin, with pickup details. Prices and cutoffs checked Dec 2, 2026; confirm "
             "on the farm's page before you order.",
     cta="Get the free Austin guide from the link in bio.",
     verification_gaps=FARM_GAPS,
     claims=[claim("rich", "Richardson details", "price", S["richardson"]),
             claim("shirt", "Shirttail details", "price", S["shirttail"]),
             claim("heb", "CM $5.98", "price", HEB_PASTURE)])

post(id="d09a-grass-fed", day=20, slot="A", format="reel", series="label_breakdown",
     topic="Grass-fed beef label",
     hooks=[H("myth", "Grass-fed beef has a USDA-approved meaning. Here it is.", "What grass-fed has to mean"),
            H("question", "Is grass-fed beef worth the extra cost?", "Is grass-fed worth it?"),
            H("number", "One word on beef labels, two requirements.", "Grass-fed: 2 requirements")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "What the grass-fed label means on beef"},
         {"visual": "fact", "kicker": "Grass-fed", "screen": "Only grass or forage after weaning",
          "say": "USDA guidance says grass-fed cattle eat only grass or forage after weaning."},
         {"visual": "fact", "screen": "Partly grass? The label has to say how much",
          "sub": "Example: 85% grass, 15% corn",
          "say": "If the diet was partly grass, the label has to say how much."},
         {"visual": "cta", "screen": "Follow for Austin beef prices next", "sub": FOLLOW,
          "say": "Follow, because Austin beef prices are next."}],
     caption="Grass-fed on a beef label: only grass or forage after weaning. Partial-grass diets must say the percentage.",
     cta="Follow for Austin beef prices.",
     verification_gaps=["Confirm wording against FSIS's 2024 animal-raising claims guideline (only the 2019 version was read)"],
     claims=[claim("gf", "grass-fed definition", "definition", S["fsis_grass"])])

post(id="d09b-how-raised-outdoor-access", day=60, slot="B", retired=True,  # John, Dec 6: take it off (no farm footage)
     format="reel", series="how_raised",
     topic="Outdoor access: what two egg farms actually show (real footage)",
     requires_footage_approval=True,
     hooks=[H("question", "What does 'outdoor access' look like on a real farm?", "What outdoor access looks like"),
            H("local", "We filmed two Texas egg farms. Here's the difference.", "Two Texas egg farms, side by side"),
            H("number", "Same label. Two very different farms.", "Same label, two farms")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Real footage, used with permission"},
         {"visual": "fact", "screen": "PLACEHOLDER: footage clip and verified claims go here",
          "say": "Placeholder. This post needs approved footage."},
         {"visual": "cta", "screen": "Follow for How It Was Raised", "say": "Follow for more."}],
     caption="PLACEHOLDER. Requires approved footage with source, location, date and permission.",
     cta="Follow for How It Was Raised.",
     claims=[claim("practice", "Farm-specific outdoor access practice", "practice")])

post(id="d10a-farm-veg-sweet-potato", day=26, slot="A", format="reel", series="farm_price",
     topic="Seasonal vegetable: grocery vs market vs farm (sweet potatoes, per pound)",
     hooks=[H("question", "Are farmers market sweet potatoes cheaper than H-E-B?", "Market sweet potatoes vs H-E-B"),
            H("number", "Per pound: store vs market vs farm.", "Per pound: store vs market vs farm"),
            H("local", "Austin's winter vegetables: where they cost less.", "Austin winter veg prices")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Per pound, Austin"},
         {"visual": "fact", "screen": "PRICES PENDING VERIFICATION", "say": "Prices pending."},
         {"visual": "cta", "screen": "Which vegetable next?", "say": "Which vegetable should we check next?"}],
     caption="Draft: sweet potatoes per pound at H-E-B, a market vendor, and a farm selling direct.",
     cta="Comment the vegetable we should check next.",
     verification_gaps=["Get dated per-pound prices from H-E-B, one market vendor's posted price list, and one farm storefront",
                        "Confirm the vendor is selling sweet potatoes that market week (organizer or vendor post)"],
     claims=[claim("prices", "per-pound prices", "price")])

post(id="d10b-ask-find-locally", day=30, slot="B", format="carousel", series="ask_austin",
     topic="What do you want to find locally? (guide demand test)",
     hooks=[H("question", "What do you wish you could find locally in Austin?"),
            H("local", "Help us build a free Austin local food guide"),
            H("number", "One question. Free Austin guide.")],
     slides=[
         {"type": "cover", "title": "", "sub": "We're building a free guide to farms, stands and markets"},
         {"type": "list", "title": "Tell us what you'd use", "items": [
             {"text": "Which markets are open this weekend"},
             {"text": "Who sells eggs, meat or produce direct"},
             {"text": "Preorder cutoffs and pickup spots"},
             {"text": "What sold out early"}]},
         {"type": "cta", "title": "Get the free guide: link in bio",
          "body": "No signup. Then DM us what you want to find locally."}],
     caption="We're building a free Austin local food guide, free on the link in bio with no signup. Comment or DM us what "
             "you want to find locally and we'll add it.",
     cta="Get the free guide from the link in bio.",
     claims=[claim("markets", "markets exist and have published schedules", "general", S["sfc"], S["tfm_mueller"])])

post(id="d11a-sale-tag", day=31, slot="A",
     verification_gaps=["Re-check the H-E-B SoCo egg prices and price cut within 7 days of posting"], format="reel", series="smart_tip",
     topic="Price cuts: compare against the regular price",
     hooks=[H("warning", "That price-cut tag can still be the pricier carton.", "A price cut isn't always the deal"),
            H("number", "Price cut: 89 cents off. Still check the unit price.", "89¢ off. Still check."),
            H("question", "Is the sale carton the cheapest one?", "Is the sale carton cheapest?")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Eggs at H-E-B SoCo"},
         {"visual": "bars", "screen": "Per dozen, pasture-raised 12 ct", "data": [
             {"label": "Central Market (no sale)", "value": 5.98},
             {"label": "Vital Farms (price cut)", "value": 6.57, "hi": True}],
          "source": "heb.com listings, H-E-B SoCo, Austin, checked Dec 2, 2026",
          "say": "The Vital Farms carton had a price cut to six fifty-seven. The store brand with no sale was still lower."},
         {"visual": "cta", "screen": "Follow for more Austin price checks", "sub": FOLLOW,
          "say": "Compare the unit price, then look at the sale. Follow for more Austin price checks."}],
     caption="A price cut makes a carton cheaper than it was, not always cheaper than the one next to it.",
     cta="Follow for more Austin price checks.",
     claims=[claim("prices", "Vital sale $6.57 vs CM $5.98", "price", HEB_PASTURE)])

post(id="d11b-hens-four-questions", day=25, slot="B", format="carousel", series="label_breakdown",  # was how_raised, retired Dec 6
     topic="Four questions behind any animal-care claim (no footage)",
     hooks=[H("number", "4 questions to ask about how hens were raised"),
            H("question", "What does 'humanely raised' actually require?"),
            H("local", "Ask these at your Austin farmers market")],
     slides=[
         {"type": "cover", "title": "", "sub": "Outdoor access, space, shelter, who checks"},
         {"type": "text", "title": "1. Outdoor access",
          "body": "How often, and for how long? USDA's free-range claim sets no minimum.", "source": "USDA AMS; FSIS 2024 notice"},
         {"type": "text", "title": "2. Space",
          "body": "Certified Humane pasture-raised: 2.5 acres per 1,000 birds, about 108 sq ft each, rotated.",
          "source": "certifiedhumane.org"},
         {"type": "text", "title": "3. Shelter",
          "body": "Is there cover outside, and where do hens go in bad weather? Ask the farmer."},
         {"type": "text", "title": "4. Who checks",
          "body": "A third-party certifier or audit tells you more than a word on the carton."},
         {"type": "cta", "title": "Save this for your next market trip", "body": FOLLOW}],
     caption="Four questions to ask about any animal-care claim. These apply to small local farms and large brands alike.",
     cta="Save this for your next market trip.",
     claims=[claim("fr", "no USDA minimum outdoor", "definition", S["ams_qa"], S["fr_2024"]),
             claim("ch", "CH pasture standard", "practice", S["ch_pasture"], S["ch_truth"])])

post(id="d12a-brown-vs-white", day=30, slot="A", format="reel", series="label_breakdown",
     topic="Brown vs white eggs",
     hooks=[H("myth", "Brown eggs aren't healthier than white eggs.", "Brown isn't healthier"),
            H("question", "Why do brown eggs cost more?", "Why do brown eggs cost more?"),
            H("number", "One egg myth, settled in 20 seconds.", "One egg myth, 20 seconds")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "", "eggs": ["cream", "butter", "cream"]},
         {"visual": "fact", "kicker": "USDA", "screen": "The hen's breed sets the shell color",
          "say": "Shell color comes from the hen's breed."},
         {"visual": "fact", "screen": "Nutrients: not significantly different",
          "say": "USDA says nutrient levels aren't significantly different between brown and white eggs."},
         {"visual": "cta", "screen": "Send this to the brown-egg person you know", "sub": FOLLOW,
          "say": "Send this to the brown egg person you know."}],
     caption="USDA FSIS: the breed of the hen determines shell color, and nutrient levels are not significantly different "
             "between white and brown eggs.",
     cta="Send this to the brown-egg person you know.",
     claims=[claim("color", "color from breed, nutrients same", "health", S["fsis_eggs"])])

RICH_DEC7 = src("https://richardsonfarms.com/order-form/", "farm_storefront",
                "Live fetch Dec 7, 2026 (page modified 2026-05-14): Free Range Chicken Eggs $8.00/dozen, 1 dozen large brown "
                "eggs, 1-6 dozen, not marked sold out. 'All orders MUST be placed by 12 pm (noon) on Friday, for a Saturday "
                "pick-up.' Pickup at Barton Creek Farmer's Market (Sat 9am-1pm, 2901 S Capital of Texas Hwy), Wolf Ranch "
                "Georgetown, or the Rockdale farm store. No minimum, delivery fee or deposit stated.", "2026-12-07")
post(id="d12b-preorder-how-it-works", day=12, slot="B", format="carousel", series="farm_price",
     topic="How farm preorders work near Austin: cutoffs, pickup, fees",
     hooks=[H("question", "How do farm preorders work in Austin?"),
            H("number", "Order by Friday. Pick up Saturday. Here's how."),
            H("warning", "Miss the cutoff, miss the eggs")],
     slides=[
         {"type": "cover", "title": "", "sub": "Cutoffs, pickup spots and fees"},
         {"type": "list", "title": "What to check before you order", "items": [
             {"text": "Order cutoff day and time"}, {"text": "Pickup location and window"},
             {"text": "Minimum order or delivery fee"}, {"text": "Price per dozen or per pound"}]},
         {"type": "text", "title": "Example: Richardson Farms",
          "body": "Order by Friday noon; Saturday pickup at Barton Creek Farmers Market. No minimum or fee listed. $8.00/dozen.",
          "source": "richardsonfarms.com/order-form, checked Dec 7, 2026"},
         {"type": "cta", "title": "Want weekly pickup details?", "body": "Free Austin guide: link in bio."}],
     caption="How farm preorders work around Austin. Always confirm the cutoff on the farm's own page.",
     cta="Get the free Austin guide from the link in bio.",
     claims=[claim("rich", "Richardson details", "price", RICH_DEC7)])

post(id="d13a-preorder-real-cost", day=21, slot="A", format="reel", series="farm_price",
     topic="Farm preorder: the real cost including minimums and fees",
     hooks=[H("number", "The real price of farm eggs includes the drive.", "Farm eggs: the real cost"),
            H("question", "Do farm preorders have hidden fees?", "Hidden fees on farm preorders?"),
            H("local", "Austin farm pickup: minimums, fees and cutoffs.", "Minimums, fees, cutoffs")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Pickup minimums and fees"},
         {"visual": "fact", "screen": "PENDING: confirm fees and minimums for 3 farms", "say": "Pending."},
         {"visual": "cta", "screen": "Follow for the result", "say": "Follow for the result."}],
     caption="Draft pending verification.",
     cta="Follow for the result.",
     verification_gaps=["Collect dated minimums, fees and cutoffs from three farm storefronts"],
     claims=[claim("fees", "minimums and fees", "price")])

post(id="d13b-ask-sold-out", day=34, slot="B", format="carousel", series="ask_austin",
     topic="What sold out at your market? (availability-report test)",
     hooks=[H("question", "What sold out at your farmers market last weekend?"),
            H("local", "Austin market regulars: what sold out early?"),
            H("number", "Tell us one thing that sold out by 10am")],
     slides=[
         {"type": "cover", "title": "", "sub": "Help other Austin shoppers plan"},
         {"type": "list", "title": "Reply with", "items": [
             {"text": "The market"}, {"text": "The item"}, {"text": "About what time it sold out"}]},
         {"type": "text", "title": "Market days",
          "body": "SFC: Sat 9 to 1 (Toney Burger Center). Mueller: Sun 10 to 2. Barton Creek: Sat 9 to 1. Bell (Cedar Park): Sat 9 to 1.",
          "source": "Organizer sites, checked Dec 2, 2026"},
         {"type": "cta", "title": "Comment: market, item, time", "body": "We'll share the patterns."}],
     caption="Help other Austin shoppers: what sold out at your market, and when?",
     cta="Comment the market, the item and the time.",
     claims=[claim("days", "market days and hours", "general", S["sfc"], S["tfm_mueller"], S["barton"], S["tfm_bell"])])

post(id="d14a-two-week-recap", day=25, slot="A", format="reel", series="smart_tip",
     topic="Two weeks of Austin egg prices: what we learned",
     hooks=[H("number", "Two weeks of Austin egg prices in 30 seconds.", "2 weeks of Austin egg prices"),
            H("question", "Where were eggs cheapest in Austin this month?", "Where were eggs cheapest?"),
            H("local", "Austin, here's what we found at the egg wall.", "What we found")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Recap"},
         {"visual": "fact", "screen": "PENDING: refreshed prices", "say": "Pending."},
         {"visual": "cta", "screen": "Follow", "say": "Follow."}],
     caption="Draft pending refreshed prices.",
     cta="Follow for next week's checks.",
     verification_gaps=["Refresh all prices used in the recap within 7 days of posting"],
     claims=[claim("prices", "recap prices", "price")])

post(id="d14b-free-guide", day=33, slot="B", format="carousel", series="ask_austin",
     topic="Free Austin local food guide (demand test: link taps and DMs)",
     hooks=[H("local", "Free: the Austin local food guide"),
            H("question", "Want one list of Austin markets, farms and pickups?"),
            H("number", "4 markets, 2 farm preorders, 1 free guide")],
     slides=[
         {"type": "cover", "title": "", "sub": "Markets, farm preorders and real prices"},
         {"type": "list", "title": "What's in it", "items": [
             {"text": "Austin-area market days and addresses"}, {"text": "Farms with preorder pickup"},
             {"text": "Dated grocery vs farm prices"}, {"text": "What other shoppers saw sold out"}]},
         {"type": "cta", "title": "Free, no signup: link in bio", "body": "DM us GUIDE with what you want added."}],
     caption="The free Austin local food guide is live on the link in bio. No signup, no email. DM us GUIDE with what "
             "you want added next.",
     cta="Get the free guide from the link in bio.",
     claims=[claim("markets", "market schedules", "general", S["sfc"], S["tfm_mueller"], S["barton"], S["tfm_bell"])])

# =========================================================== WEEK 3: LABEL COMPARISONS (viral carousel formats)
# Formats: big outlined headline over a food photo, side-by-side ingredient labels with prices,
# labelled photo grid. Ingredients copied in label order from the retailer listing. No scores,
# no health verdicts. Prices are H-E-B SoCo online prices (store set in the browser), Dec 4, 2026.
C4 = "2026-12-04"
S4 = {
    "heb_pb": src("https://www.heb.com/product-detail/h-e-b-natural-7g-protein-creamy-peanut-butter-16-oz/8918546",
                  "retailer_listing", "H-E-B SoCo (Austin) listing, 2026-12-04 16:35 CT: H-E-B Natural 7g Protein Creamy "
                  "Peanut Butter 16 oz $1.95 each ($0.12/oz); ingredients: Peanuts, Cane Sugar, Palm Oil, Salt, Molasses", C4),
    "jif": src("https://www.heb.com/product-detail/jif-creamy-peanut-butter-16-oz/116561", "retailer_listing",
               "H-E-B SoCo (Austin) listing, 2026-12-04 16:35 CT: Jif Creamy Peanut Butter 16 oz $2.98 ($0.19/oz); ingredients: Roasted Peanuts, Sugar, Contains 2% or "
               "less of: Molasses, Fully Hydrogenated Vegetable Oils (Rapeseed and Soybean), Mono and Diglycerides, "
               "Salt", C4),
    "heb_butter": src("https://www.heb.com/product-detail/h-e-b-sweet-cream-salted-butter-sticks/126467",
                      "retailer_listing", "H-E-B SoCo (Austin) listing, 2026-12-04 16:35 CT: H-E-B Sweet Cream Salted Butter "
                      "Sticks 4 ct (pack shows net wt 16 oz), 'Price cut' $3.58 each, was $3.98 ($0.22/oz); "
                      "ingredients: Pasteurized Cream, Salt", C4),
    "icbinb": src("https://www.heb.com/product-detail/i-can-t-believe-it-s-not-butter-original-spread-15-oz/122114",
                  "retailer_listing", "H-E-B SoCo (Austin) listing, 2026-12-04 16:35 CT: I Can't Believe It's Not Butter! "
                  "Original Spread 15 oz $3.97 ($0.26/oz); "
                  "ingredients: Water, Good Oils (Soybean, Palm Kernel, Palm), Salt, Lecithin (Soy), Natural Flavors, "
                  "Lactic Acid, Vitamins (E, D2, A, B12), Beta Carotene (Color)", C4),
    "cfr_order": src("https://www.ecfr.gov/current/title-21/chapter-I/subchapter-B/part-101/subpart-A/section-101.4",
                     "standard", "21 CFR 101.4(a)(1): ingredients listed in descending order of predominance by weight; "
                     "(a)(2): ingredients at 2% or less may follow a 'Contains 2 percent or less of' statement", C4),
}
NEXT_UP = "Comment one. The most votes gets compared next."

post(id="d15b-peanut-butter-labels", day=21, slot="B", format="carousel", series="label_breakdown",
     topic="H-E-B Natural vs Jif creamy peanut butter: price and ingredients",
     hooks=[H("number", "Same size jar. $1.03 cheaper."),
            H("question", "Store brand or Jif? Read the back first."),
            H("local", "Austin H-E-B peanut butter, label vs label")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "photo_title", "title": "", "sub": "H-E-B Natural vs Jif Creamy, 16 oz each",
          "photo_query": "peanut butter"},
         {"type": "labels", "title": "Same 16 oz. Read the back.",
          "products": [
              {"name": "H-E-B Natural 7g Protein Creamy", "size": "16 oz jar", "price": "$1.95",
               "unit": "$0.12 / oz", "count": 5, "hi": True,
               "ingredients": ["Peanuts", "Cane Sugar", "Palm Oil", "Salt", "Molasses"]},
              {"name": "Jif Creamy", "size": "16 oz jar", "price": "$2.98", "unit": "$0.19 / oz", "count": 6,
               "ingredients": ["Roasted Peanuts", "Sugar", "Contains 2% or less of:", "  Molasses",
                               "  Fully Hydrogenated Vegetable Oils (Rapeseed and Soybean)",
                               "  Mono and Diglycerides", "  Salt"]}],
          "source": "H-E-B SoCo online prices, Dec 4, 2026. Ingredients in label order. Prices change."},
         {"type": "text", "title": "Spot the difference",
          "body": "Both start with peanuts and add sugar, molasses and salt. H-E-B Natural adds palm oil. "
                  "Jif adds fully hydrogenated rapeseed and soybean oils plus mono and diglycerides.",
          "source": "Labels list ingredients by weight, most first (21 CFR 101.4)"},
         {"type": "text", "title": "12¢ vs 19¢ an ounce",
          "body": "$1.95 vs $2.98 for the same 16 oz jar. That's $1.03 back every time you buy one."},
         {"type": "grid", "title": "Which aisle next?",
          "tiles": [{"label": "Mayo", "photo_query": "mayonnaise"}, {"label": "Bread", "photo_query": "bread loaf"},
                    {"label": "Ketchup", "photo_query": "ketchup"}, {"label": "Yogurt", "photo_query": "yogurt"}],
          "body": NEXT_UP}],
     caption="Same 16 oz jar at H-E-B SoCo: $1.95 for H-E-B Natural Creamy vs $2.98 for Jif Creamy. "
             "Both ingredient lists are on slide 2, in label order.\n\nOnline prices for H-E-B SoCo, checked Dec 4, 2026. "
             "They change and vary by store.",
     cta="Comment the aisle we should compare next.",
     first_comment="Sources: heb.com product listings for the SoCo store: H-E-B Natural 7g Protein Creamy Peanut Butter and Jif Creamy "
                   "Peanut Butter, checked Dec 4, 2026. Ingredient order rule: 21 CFR 101.4.",
     claims=[claim("pb_price", "H-E-B Natural $1.95 ($0.12/oz) vs Jif $2.98 ($0.19/oz), 16 oz each",
                   "price", S4["heb_pb"], S4["jif"]),
             claim("pb_ingr", "Ingredient lists in label order", "general", S4["heb_pb"], S4["jif"]),
             claim("order", "Ingredients listed by weight, most first", "definition", S4["cfr_order"])])

post(id="d16b-butter-vs-spread", day=4, slot="B", format="carousel", series="label_breakdown",
     topic="H-E-B salted butter vs I Can't Believe It's Not Butter: price and ingredients",
     hooks=[H("myth", "Real butter is cheaper than the spread right now."),
            H("number", "2 ingredients vs 8. The butter costs less."),
            H("myth", "Butter vs spread: same price, different label")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "photo_title", "title": "", "sub": "H-E-B salted butter vs I Can't Believe It's Not Butter! Original",
          "photo_query": "butter"},
         {"type": "labels", "title": "22¢ vs 26¢ an ounce",
          "products": [
              {"name": "H-E-B Sweet Cream Salted Butter", "size": "4 sticks, 1 lb", "price": "$3.58",
               "unit": "$0.22 / oz · price cut", "count": 2, "hi": True, "ingredients": ["Pasteurized Cream", "Salt"]},
              {"name": "I Can't Believe It's Not Butter! Original", "size": "15 oz tub", "price": "$3.97",
               "unit": "$0.26 / oz", "count": 8,
               "ingredients": ["Water", "Good Oils (Soybean, Palm Kernel, Palm)", "Salt", "Lecithin (Soy)",
                               "Natural Flavors", "Lactic Acid", "Vitamins (E, D2, A, B12)", "Beta Carotene (Color)"]}],
          "source": "H-E-B SoCo online prices, Dec 4, 2026; butter was $3.98 before the price cut. Ingredients in label order."},
         {"type": "text", "title": "Read the first ingredient",
          "body": "Labels list ingredients by weight, most first. The butter starts with cream. "
                  "The spread starts with water, then oils.",
          "source": "21 CFR 101.4(a)(1)"},
         {"type": "grid", "title": "What should we compare next?",
          "tiles": [{"label": "Creamer", "photo_query": "coffee creamer"},
                    {"label": "Shredded cheese", "photo_query": "grated cheese"},
                    {"label": "Salad dressing", "photo_query": "salad dressing"},
                    {"label": "Pasta sauce", "photo_query": "tomato sauce"}],
          "body": NEXT_UP}],
     caption="H-E-B Sweet Cream Salted Butter: $3.58 on a price cut (was $3.98), 22¢ an ounce, 2 ingredients. "
             "I Can't Believe It's Not Butter! Original: $3.97, 26¢ an ounce, 8 ingredients. Full lists on slide 2.\n\n"
             "Online prices for H-E-B SoCo, checked Dec 4, 2026. They change and vary by store.",
     cta="Comment what we should compare next.",
     first_comment="Sources: heb.com product listings for the SoCo store: H-E-B Sweet Cream Salted Butter Sticks and I Can't Believe "
                   "It's Not Butter! Original Spread, checked Dec 4, 2026. Ingredient order rule: 21 CFR 101.4.",
     claims=[claim("bu_price", "Butter $3.58 price cut, was $3.98 ($0.22/oz) vs spread $3.97 ($0.26/oz)", "price", S4["heb_butter"], S4["icbinb"]),
             claim("bu_ingr", "Ingredient lists in label order", "general", S4["heb_butter"], S4["icbinb"]),
             claim("order", "Ingredients listed by weight, most first", "definition", S4["cfr_order"])])

# =========================================================== TIKTOK-ONLY EVENING REELS (slot C, 8:30 PM)
# Label and food-safety facts from federal sources. No prices, so they never go stale.
C3 = "2026-12-03"
S3 = {
    "dating": src("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/food-product-dating",
                  "standard", "FSIS Food Product Dating: except infant formula, dating not required by federal rules; "
                  "Best if Used By = best flavor or quality, not a purchase or safety date; Sell-By tells the store how long "
                  "to display for inventory, not a safety date; Use-By = last date for peak quality, not a safety date "
                  "except infant formula; product should be safe if handled properly until spoilage is evident; store eggs "
                  "in the coldest part of the refrigerator, not in the door", C3),
    "fda_eggs": src("https://www.fda.gov/food/buy-store-serve-safe-food/egg-safety-what-you-need-know", "standard",
                    "FDA Egg Safety: store eggs in their original carton and use within 3 weeks for best quality; "
                    "refrigerate at 40 F or below", C3),
    "terms": src("https://www.fsis.usda.gov/es/node/3311", "standard",
                 "FSIS labeling terms: hormones are not allowed in raising hogs or poultry, so 'no hormones added' on pork "
                 "or poultry must say federal regulations prohibit hormones; 'no antibiotics added' allowed with producer "
                 "documentation; 'fresh' poultry has never been below 26 F", C3),
    "pusa": src("https://www.govinfo.gov/content/pkg/FR-2024-03-18/html/2024-05479.htm", "standard",
                "FSIS final rule, Mar 18, 2024: 'Product of USA' and 'Made in the USA' on meat, poultry and egg products "
                "only if born, raised, slaughtered and processed in the US; compliance date Jan 1, 2026", C3),
}
TT_TAGS = ["#groceryshopping", "#foodlabels", "#austin", "#grocerytips"]

post(id="c03-best-if-used-by", day=3, slot="C", format="reel", series="smart_tip",
     topic="Best if Used By is not a safety date", hashtags=TT_TAGS,
     hooks=[H("myth", "That date on your food isn't a safety deadline.", "That date isn't a safety deadline"),
            H("question", "Do you toss food the day after the date?", "Toss it the day after the date?"),
            H("warning", "Stop throwing out food because of this date.", "Stop tossing food over this date")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "What the dates on food mean"},
         {"visual": "fact", "kicker": "Best if used by", "screen": "Best flavor or quality",
          "say": "USDA says Best if Used By is about flavor and quality. It is not a purchase or safety date."},
         {"visual": "fact", "kicker": "Not required", "screen": "Federal law only requires dates on infant formula",
          "say": "Except for infant formula, federal rules don't even require a date on food."},
         {"visual": "fact", "kicker": "The real test", "screen": "Handled right, it's safe until it spoils",
          "say": "If it was stored properly, USDA says it should be safe until you see signs of spoilage."},
         {"visual": "cta", "screen": "Follow for grocery label facts", "sub": FOLLOW,
          "say": "Follow for more grocery label facts."}],
     caption="Best if Used By = best flavor or quality, not a safety date (USDA FSIS). Except infant formula, federal "
             "rules don't require food dates at all. Stored properly, food should be safe until spoilage shows.",
     cta="Follow for more grocery label facts.",
     first_comment="Source: USDA FSIS, Food Product Dating. Checked Dec 3, 2026.",
     claims=[claim("bbd", "Best if Used By is about quality, not safety", "definition", S3["dating"]),
             claim("req", "Dating not required except infant formula", "definition", S3["dating"]),
             claim("safe", "Safe until spoilage if handled properly", "health", S3["dating"])])

post(id="c04-sell-by", day=4, slot="C", format="reel", series="smart_tip",
     topic="Sell-By dates are for the store", hashtags=TT_TAGS,
     hooks=[H("myth", "The Sell-By date isn't for you. It's for the store.", "Sell-By is for the store"),
            H("question", "Who is the Sell-By date actually for?", "Who is Sell-By for?"),
            H("number", "3 food dates. Only 1 rule matters for safety.", "3 food dates, decoded")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Sell-By, Use-By, Best if Used By"},
         {"visual": "fact", "kicker": "Sell-By", "screen": "Tells the store how long to display it",
          "say": "USDA says Sell-By tells the store how long to keep a product on display. It is not a safety date."},
         {"visual": "fact", "kicker": "Use-By", "screen": "Last date for peak quality",
          "say": "Use-By is the last date recommended for peak quality. It's not a safety date either, except on infant formula."},
         {"visual": "fact", "kicker": "Best if used by", "screen": "Best flavor or quality",
          "say": "And Best if Used By is about flavor and quality."},
         {"visual": "cta", "screen": "Send this to the person who cleans out the fridge", "sub": FOLLOW,
          "say": "Send this to whoever cleans out your fridge."}],
     caption="Sell-By = how long the store displays it. Use-By = last date for peak quality. Best if Used By = best "
             "flavor or quality. None is a safety date, except Use-By on infant formula (USDA FSIS).",
     cta="Send this to whoever cleans out your fridge.",
     first_comment="Source: USDA FSIS, Food Product Dating. Checked Dec 3, 2026.",
     claims=[claim("sell", "Sell-By is for store inventory, not safety", "definition", S3["dating"]),
             claim("use", "Use-By is peak quality, not safety except infant formula", "definition", S3["dating"])])

post(id="c05-no-hormones-chicken", day=5, slot="C", format="reel", series="label_breakdown",
     topic="No hormones added on chicken", hashtags=TT_TAGS,
     hooks=[H("myth", "Every chicken in the store is raised without added hormones.", "All chicken: no added hormones"),
            H("warning", "Paying more for 'no hormones' chicken? Read this.", "Paying more for 'no hormones'?"),
            H("question", "Is 'no hormones added' chicken worth extra?", "Is 'no hormones' worth extra?")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "What the label really tells you"},
         {"visual": "fact", "kicker": "USDA rule", "screen": "Hormones aren't allowed in raising poultry or hogs",
          "say": "USDA says hormones are not allowed in raising poultry or hogs. That's every chicken and every pork chop."},
         {"visual": "fact", "kicker": "The fine print", "screen": "'Federal regulations prohibit the use of hormones'",
          "say": "So a 'no hormones added' chicken label has to add that federal regulations prohibit hormones."},
         {"visual": "fact", "kicker": "Shop smarter", "screen": "Compare price per pound instead",
          "say": "On chicken and pork, that claim isn't a reason to pay more. Compare the price per pound instead."},
         {"visual": "cta", "screen": "Follow for label breakdowns", "sub": FOLLOW, "say": "Follow for more label breakdowns."}],
     caption="Hormones aren't allowed in raising poultry or hogs (USDA FSIS), so 'no hormones added' on chicken or pork "
             "must say federal regulations prohibit them. Compare price per pound instead.",
     cta="Follow for more label breakdowns.",
     first_comment="Source: USDA FSIS, Meat and Poultry Labeling Terms. Checked Dec 3, 2026.",
     claims=[claim("ban", "Hormones not allowed in raising poultry or hogs", "definition", S3["terms"]),
             claim("stmt", "'No hormones added' on poultry/pork must state federal prohibition", "definition", S3["terms"])])

post(id="c06-eggs-fridge-door", day=6, slot="C", format="reel", series="smart_tip",
     topic="Where to keep eggs in the fridge", hashtags=TT_TAGS,
     hooks=[H("warning", "Stop keeping your eggs in the fridge door.", "Stop keeping eggs in the door"),
            H("question", "Where should eggs go in your fridge?", "Where do eggs go in the fridge?"),
            H("myth", "The egg tray in your fridge door is the wrong spot.", "The egg tray is the wrong spot")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Where eggs keep best"},
         {"visual": "fact", "kicker": "Where", "screen": "Coldest part of the fridge, not the door",
          "say": "USDA says keep eggs in the coldest part of the fridge, not in the door."},
         {"visual": "fact", "kicker": "How", "screen": "In the original carton, at 40°F or below",
          "say": "FDA says leave them in the original carton, with the fridge at 40 degrees or below."},
         {"visual": "fact", "kicker": "How long", "screen": "Use within 3 weeks for best quality",
          "say": "And use them within three weeks for the best quality."},
         {"visual": "cta", "screen": "Save this for your next grocery run", "sub": FOLLOW, "say": "Save this for your next grocery run."}],
     caption="Eggs go in the coldest part of the fridge, not the door (USDA FSIS). Keep them in the carton at 40°F or "
             "below and use within 3 weeks for best quality (FDA).",
     cta="Save this for your next grocery run.",
     first_comment="Sources: USDA FSIS, Food Product Dating; FDA, Egg Safety: What You Need to Know. Checked Dec 3, 2026.",
     claims=[claim("door", "Coldest part of fridge, not the door", "health", S3["dating"]),
             claim("carton", "Original carton, 40F or below, within 3 weeks for best quality", "health", S3["fda_eggs"])])

post(id="c07-product-of-usa", day=7, slot="C", format="reel", series="label_breakdown",
     topic="New Product of USA rule for meat, poultry and eggs", hashtags=TT_TAGS,
     hooks=[H("myth", "'Product of USA' on meat used to mean a lot less.", "'Product of USA' used to mean less"),
            H("question", "What does 'Product of USA' on meat mean now?", "'Product of USA' means what now?"),
            H("number", "4 steps have to happen in the US now.", "4 steps, all in the US")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "The 2026 label rule"},
         {"visual": "fact", "kicker": "Since Jan 1, 2026", "screen": "Born, raised, slaughtered and processed in the US",
          "say": "Since January first, 2026, 'Product of USA' on meat, poultry and egg products means the animal was born, raised, slaughtered and processed here."},
         {"visual": "fact", "kicker": "Who sets it", "screen": "USDA's Food Safety and Inspection Service",
          "say": "That's a USDA rule, finalized in March 2024."},
         {"visual": "fact", "kicker": "Still optional", "screen": "Brands choose whether to use it",
          "say": "The claim is voluntary, so no label doesn't mean imported. It just means the brand didn't claim it."},
         {"visual": "cta", "screen": "Follow for label breakdowns", "sub": FOLLOW, "say": "Follow for more label breakdowns."}],
     caption="Since Jan 1, 2026, 'Product of USA' or 'Made in the USA' on meat, poultry and egg products means born, "
             "raised, slaughtered and processed in the US (USDA FSIS rule, Mar 2024). The claim is voluntary.",
     cta="Follow for more label breakdowns.",
     first_comment="Source: Federal Register, Mar 18, 2024, Voluntary Labeling of FSIS-Regulated Products With "
                   "U.S.-Origin Claims. Checked Dec 3, 2026.",
     claims=[claim("pusa", "Product of USA = born, raised, slaughtered, processed in US; from Jan 1, 2026", "definition",
                   S3["pusa"]),
             claim("vol", "The claim is voluntary", "definition", S3["pusa"])])

post(id="c08-fresh-chicken", day=8, slot="C", format="reel", series="label_breakdown",
     topic="What 'fresh' means on chicken", hashtags=TT_TAGS,
     hooks=[H("number", "'Fresh' chicken has a temperature rule: 26 degrees.", "'Fresh' chicken: the 26° rule"),
            H("question", "What does 'fresh' on chicken actually mean?", "What does 'fresh' chicken mean?"),
            H("myth", "'Fresh' chicken doesn't mean it came in today.", "'Fresh' doesn't mean today")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "One word, one temperature"},
         {"visual": "fact", "kicker": "USDA rule", "screen": "Never below 26°F",
          "say": "On whole chicken and cuts, USDA says 'fresh' means it has never been below 26 degrees."},
         {"visual": "fact", "kicker": "What it isn't", "screen": "Not a promise about when it was packed",
          "say": "It's a temperature rule. It doesn't tell you when the chicken was packed."},
         {"visual": "fact", "kicker": "Shop smarter", "screen": "Frozen can be the better deal",
          "say": "So compare price per pound on fresh and frozen before you pick."},
         {"visual": "cta", "screen": "Follow for label breakdowns", "sub": FOLLOW, "say": "Follow for more label breakdowns."}],
     caption="'Fresh' on whole poultry and cuts means it has never been below 26°F (USDA FSIS). It's a temperature "
             "rule, not a packing date. Compare price per pound on fresh and frozen.",
     cta="Follow for more label breakdowns.",
     first_comment="Source: USDA FSIS, Meat and Poultry Labeling Terms. Checked Dec 3, 2026.",
     claims=[claim("fresh", "'Fresh' poultry never below 26F", "definition", S3["terms"])])

post(id="c09-no-antibiotics", day=9, slot="C", format="reel", series="label_breakdown",
     topic="No antibiotics added label", hashtags=TT_TAGS,
     hooks=[H("question", "Who checks 'no antibiotics' on meat labels?", "Who checks 'no antibiotics'?"),
            H("myth", "'No antibiotics added' needs paperwork behind it.", "'No antibiotics' needs paperwork"),
            H("warning", "Read this before paying extra for 'no antibiotics'.", "Before paying extra for it")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "What backs the claim"},
         {"visual": "fact", "kicker": "USDA rule", "screen": "Allowed with producer documentation",
          "say": "USDA allows 'no antibiotics added' on meat and poultry labels if the producer provides enough documentation."},
         {"visual": "fact", "kicker": "Not the same", "screen": "Unlike hormones, antibiotics are allowed",
          "say": "That's different from hormones, which aren't allowed in poultry at all. So this claim does say something."},
         {"visual": "fact", "kicker": "Shop smarter", "screen": "Look for a third-party certifier too",
          "say": "If it matters to you, look for a third-party certifier on the package as well."},
         {"visual": "cta", "screen": "Follow for label breakdowns", "sub": FOLLOW, "say": "Follow for more label breakdowns."}],
     caption="'No antibiotics added' may appear on meat and poultry labels if the producer gives USDA enough "
             "documentation (FSIS). Hormones are banned in poultry, but antibiotics aren't, so this claim means more.",
     cta="Follow for more label breakdowns.",
     first_comment="Source: USDA FSIS, Meat and Poultry Labeling Terms. Checked Dec 3, 2026.",
     claims=[claim("abx", "'No antibiotics added' allowed with producer documentation", "definition", S3["terms"]),
             claim("ban", "Hormones not allowed in raising poultry", "definition", S3["terms"])])

# =========================================================== WEEK 3: MYTH/FACT, "WTF IS", NEWS CARD (formats John shared Dec 4)
# Myth/fact and "wtf is" reuse federal sources already checked above, so they carry no prices and don't go stale.
post(id="d17b-label-myths", day=3, slot="B", format="carousel", series="label_breakdown",
     topic="Five grocery label myths, corrected with USDA sources",
     hooks=[H("number", "5 grocery label myths you probably believe"),
            H("myth", "Brown eggs aren't better. Here's what else isn't true."),
            H("question", "Which of these label myths did you believe?")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "photo_title", "title": "", "sub": "Corrected with USDA and FSIS sources", "photo_query": "grocery store aisle"},
         {"type": "myth_fact", "myth": "Brown eggs are healthier",
          "fact": "Shell color comes from the hen's breed. Nutrients don't differ much.",
          "myth_query": "brown eggs", "fact_query": "hens farm", "source": "USDA FSIS, Shell Eggs from Farm to Table"},
         {"type": "myth_fact", "myth": "Past the sell-by date means toss it",
          "fact": "Sell-by tells the store how long to display it. It isn't a safety date.",
          "myth_query": "grocery store aisle", "fact_query": "refrigerator food", "source": "USDA FSIS, Food Product Dating"},
         {"type": "myth_fact", "myth": "\"No hormones\" chicken is special",
          "fact": "Federal rules ban added hormones in all chicken and pork.",
          "myth_query": "raw chicken", "fact_query": "chickens in barn", "source": "USDA FSIS, Meat and Poultry Labeling Terms"},
         {"type": "myth_fact", "myth": "\"Natural\" means organic",
          "fact": "Natural means no artificial ingredients or added color, minimally processed. Organic is a separate rule.",
          "myth_query": "vegetables market", "fact_query": "organic vegetables", "source": "USDA FSIS, Meat and Poultry Labeling Terms"},
         {"type": "myth_fact", "myth": "The fridge door is fine for eggs",
          "fact": "Store eggs in the coldest part of the fridge, not the door.",
          "myth_query": "refrigerator food", "fact_query": "egg carton", "source": "USDA FSIS, Food Product Dating"},
         {"type": "cta", "title": "Which one surprised you?", "body": "Comment the number. Save this for your next grocery run."}],
     caption="Five label myths, corrected:\n1. Shell color comes from the hen's breed. Brown and white eggs don't differ "
             "much in nutrients.\n2. Sell-by tells the store how long to display a product. It isn't a safety date.\n"
             "3. Federal rules ban added hormones in all poultry and pork.\n4. \"Natural\" means no artificial ingredients "
             "or added color, minimally processed. It isn't organic.\n5. Keep eggs in the coldest part of the fridge, not the door.",
     cta="Comment the number that surprised you.",
     first_comment="Sources: USDA FSIS Shell Eggs from Farm to Table; FSIS Food Product Dating; FSIS Meat and Poultry "
                   "Labeling Terms (fsis.usda.gov). Checked Dec 2 to 3, 2026.",
     claims=[claim("shell", "Shell color from breed; nutrients not significantly different", "definition", S["fsis_eggs"]),
             claim("sellby", "Sell-by is a display date, not a safety date", "definition", S3["dating"]),
             claim("hormones", "Hormones not allowed in poultry or pork", "definition", S3["terms"]),
             claim("natural", "FSIS natural definition", "definition", S["fsis_terms"]),
             claim("door", "Store eggs in the coldest part, not the door", "practice", S3["dating"])])

post(id="d18b-wtf-pasture-raised", day=20, slot="B", format="carousel", series="label_breakdown",
     topic="What pasture-raised means on an egg carton",
     hooks=[H("question", "wtf is pasture-raised"),
            H("myth", "Pasture-raised has no USDA definition"),
            H("number", "108 square feet per hen, if the carton is certified")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "photo_title", "style": "wtf", "title": "", "photo_query": "hens farm"},
         {"type": "text", "title": "USDA doesn't define it",
          "body": "No federal rule sets how much pasture a \"pasture-raised\" hen gets. In 2024, FSIS chose not to "
                  "write definitions for raising claims.", "source": "FSIS notice, Federal Register, Sept 10, 2024"},
         {"type": "text", "title": "A certifier sets the bar",
          "body": "Certified Humane's pasture-raised standard: 2.5 acres per 1,000 birds, about 108 sq ft per hen, "
                  "with the pasture rotated.", "source": "Certified Humane pasture-raised standard"},
         {"type": "text", "title": "Free-range is a different promise",
          "body": "Free-range means cage-free hens with access to the outdoors. USDA sets no minimum time or space.",
          "source": "USDA AMS shell egg Q&A"},
         {"type": "cta", "title": "Check the carton for a certifier", "body": "Then compare the unit price. " + FOLLOW}],
     caption="Pasture-raised has no USDA definition. A certifier's logo on the carton tells you whose rules apply. "
             "Certified Humane's pasture-raised standard is 2.5 acres per 1,000 birds (about 108 sq ft each), rotated. "
             "Free-range means outdoor access, with no USDA minimum.",
     cta="Save this for your next egg run.",
     first_comment="Sources: FSIS notice, Federal Register Sept 10, 2024 (govinfo.gov); Certified Humane pasture-raised "
                   "standard (certifiedhumane.org); USDA AMS shell egg Q&A. Checked Dec 2, 2026.",
     claims=[claim("nodef", "No USDA definition for pasture-raised", "definition", S["fr_2024"]),
             claim("ch", "Certified Humane 2.5 acres per 1,000 birds, 108 sq ft, rotated", "definition", S["ch_pasture"], S["ch_truth"]),
             claim("fr", "Free-range = outdoor access, no USDA minimum", "definition", S["ams_qa"], S["usda_blog"])])

SB25 = {
    "hb": src("https://www.haynesboone.com/news/alerts/an-update-on-warnings-on-texas-food-labels-administrative",
              "news", "Haynes Boone, Mar 7, 2026: SB 25 warning for 44 listed ingredients on labels developed or "
              "copyrighted on or after Jan 1, 2027; W.D. Tex. preliminary injunction Feb 11, 2026 bars AG enforcement "
              "against the four plaintiff associations and their members; AG appealed to the Fifth Circuit Mar 5, 2026; "
              "DSHS final rule adopted Feb 20, 2026", C4),
    "cov": src("https://www.cov.com/en/news-and-insights/insights/2026/02/court-enjoins-texas-sb-25-food-label-warning-requirement",
               "news", "Covington, Feb 12, 2026: injunction covers only the four plaintiff trade associations and members", C4),
}
post(id="d19b-texas-warning-labels", day=32, slot="B", format="carousel", series="smart_tip",
     topic="Texas food warning labels (SB 25): where things stand",
     hooks=[H("local", "Texas wants warning labels on some foods. A court hit pause."),
            H("question", "Will Texas groceries get warning labels in 2027?"),
            H("number", "44 ingredients. 1 Texas warning label. On hold.")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "headline", "title": "", "badge": "Texas", "kicker": "TEXAS GROCERY NEWS",
          "sub": "SB 25 food warning labels", "photo_query": "grocery store aisle"},
         {"type": "text", "title": "What the law says",
          "body": "Foods with any of 44 listed ingredients would carry a warning that the ingredient isn't recommended "
                  "in Australia, Canada, the EU or the UK. It applies to labels made on or after Jan 1, 2027.",
          "source": "Haynes Boone summary of SB 25 and the DSHS rule, Mar 2026"},
         {"type": "text", "title": "Why it's on hold",
          "body": "Four food and grocery trade groups sued. On Feb 11, 2026 a federal court blocked enforcement against "
                  "those groups and their members. Texas appealed.",
          "source": "Covington, Feb 2026; Haynes Boone, Mar 2026"},
         {"type": "cta", "title": "We'll post when the court rules", "body": FOLLOW}],
     caption="Texas SB 25 would put a warning on foods with any of 44 listed ingredients, for labels made on or after "
             "Jan 1, 2027. A federal court blocked enforcement against the four trade groups that sued and their "
             "members on Feb 11, 2026, and Texas appealed.",
     cta="Follow for updates.",
     first_comment="Sources: Haynes Boone (Mar 7, 2026) and Covington (Feb 12, 2026) client alerts on SB 25.",
     verification_gaps=["Confirm the current status of the SB 25 case (Fifth Circuit appeal and any later ruling) "
                        "within 3 days of posting; the newest source read is from March 2026"],
     claims=[claim("law", "SB 25 warning requirement, 44 ingredients, labels from Jan 1, 2027", "general", SB25["hb"]),
             claim("block", "Feb 11, 2026 injunction limited to plaintiffs and members; appeal Mar 5, 2026", "general",
                   SB25["hb"], SB25["cov"])])

# =========================================================== EVERGREEN QUEUE
post(id="e01-pack-date", evergreen=True, priority=1, format="carousel", series="evergreen",
     topic="Read the pack date on an egg carton",
     hooks=[H("number", "The 3-digit code on your egg carton is a date"),
            H("question", "How old are the eggs in your fridge?"),
            H("warning", "Check this number before you buy eggs")],
     chosen_hook=0,
     slides=[
         {"type": "cover", "title": "", "sub": "How to read the pack date"},
         {"type": "text", "title": "Find the 3-digit number",
          "body": "On USDA-graded cartons, it's the day of the year the eggs were packed. 001 is January 1. 365 is December 31.",
          "source": "USDA AMS shell egg Q&A"},
         {"type": "compare", "title": "Examples",
          "cards": [{"label": "Code 032", "price": "Feb 1", "unit": "packed"},
                    {"label": "Code 336", "price": "Dec 2", "unit": "packed (2026)", "hi": True}]},
         {"type": "text", "title": "Sell-by and exp dates",
          "body": "They're optional. When a carton has one, it can be no more than 30 days after the pack date.",
          "source": "USDA FSIS, shell eggs from farm to table"},
         {"type": "cta", "title": "Save this and check your fridge", "body": FOLLOW}],
     caption="The 3-digit number on a USDA-graded egg carton is the pack date: the day of the year the eggs were packed "
             "(001 = Jan 1). Sell-by/exp dates are optional; if present, they can't be more than 30 days after packing.",
     cta="Save this and check your fridge.",
     claims=[claim("pack", "pack date day-of-year", "definition", S["ams_qa"]),
             claim("sellby", "sell-by max 30 days after pack", "definition", S["fsis_eggs"])],
     sample=True)

post(id="e02-shell-color", evergreen=True, priority=2, format="carousel", series="evergreen",
     topic="Shell color and nutrition",
     hooks=[H("myth", "Brown eggs aren't healthier. Here's why."),
            H("question", "Brown or white eggs: which is better?"),
            H("number", "1 egg myth, 3 slides")],
     slides=[
         {"type": "cover", "title": "", "sub": "What shell color tells you"},
         {"type": "text", "title": "Breed sets the color", "body": "The hen's breed determines shell color.", "source": "USDA FSIS"},
         {"type": "text", "title": "Nutrition: no real difference",
          "body": "Nutrient levels aren't significantly different in white and brown eggs.", "source": "USDA FSIS"},
         {"type": "cta", "title": "Compare price per egg instead", "body": FOLLOW}],
     caption="Shell color comes from the hen's breed. Nutrients aren't significantly different (USDA FSIS).",
     cta="Follow for Austin grocery prices.",
     claims=[claim("color", "shell color", "health", S["fsis_eggs"]), claim("q", "quality", "definition", S["ams_qa"])])

post(id="e03-natural-carousel", evergreen=True, priority=3, format="carousel", series="evergreen",
     topic="'Natural' label",
     hooks=[H("question", "What does 'natural' mean on meat?"),
            H("myth", "'Natural' says less than you think"),
            H("number", "3 things 'natural' means on meat")],
     slides=[
         {"type": "cover", "title": "", "sub": "USDA FSIS definition"},
         {"type": "list", "title": "'Natural' means", "items": [
             {"text": "No artificial ingredients"}, {"text": "No added color"}, {"text": "Minimally processed"}],
          "source": "USDA FSIS meat and poultry labeling terms"},
         {"type": "text", "title": "For raising practices",
          "body": "Look for a separate claim like grass-fed or free-range, ideally with a certifier."},
         {"type": "cta", "title": "Save for your next meat run", "body": FOLLOW}],
     caption="'Natural' on meat and poultry: no artificial ingredient or added color, minimally processed (USDA FSIS).",
     cta="Save for your next meat run.",
     claims=[claim("nat", "natural definition", "definition", S["fsis_terms"])])

post(id="e04-vendor-questions", evergreen=True, priority=4, format="carousel", series="evergreen",
     topic="Questions to ask an egg vendor",
     hooks=[H("number", "5 questions to ask an egg vendor"),
            H("local", "Bring these to your Austin farmers market"),
            H("question", "What should you ask before buying farm eggs?")],
     slides=[
         {"type": "cover", "title": "", "sub": "Friendly, specific, quick"},
         {"type": "list", "title": "Ask", "items": [
             {"mark": "q", "text": "How much time are the hens outside?"},
             {"mark": "q", "text": "How much space do they have?"},
             {"mark": "q", "text": "What do they eat?"},
             {"mark": "q", "text": "Is anyone certifying or auditing it?"},
             {"mark": "q", "text": "Can I preorder for pickup?"}]},
         {"type": "text", "title": "Why ask",
          "body": "Free-range has no USDA minimum outdoor time, and pasture-raised has no USDA definition.",
          "source": "USDA AMS; FSIS 2024 notice"},
         {"type": "cta", "title": "Save this for Saturday", "body": FOLLOW}],
     caption="Five questions to ask an egg vendor at the market.",
     cta="Save this for Saturday.",
     claims=[claim("fr", "no USDA minimum", "definition", S["ams_qa"], S["fr_2024"])])

post(id="e05-pack-date-reel", evergreen=True, priority=2, format="reel", series="evergreen",
     topic="Pack date in 20 seconds",
     hooks=[H("number", "That 3-digit number on your egg carton is a date.", "That 3-digit number is a date"),
            H("question", "How old are the eggs you just bought?", "How old are your eggs?"),
            H("warning", "Check this before you buy eggs.", "Check this before you buy eggs")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Read the pack date", "eggs": ["cream", "cream", "butter"]},
         {"visual": "fact", "screen": "001 = January 1. 365 = December 31.",
          "say": "On USDA-graded cartons, the three-digit code is the day of the year the eggs were packed."},
         {"visual": "fact", "screen": "Sell-by: optional, max 30 days after packing",
          "say": "Sell-by dates are optional. When there is one, it can't be more than thirty days after packing."},
         {"visual": "cta", "screen": "Check your fridge", "sub": FOLLOW,
          "say": "Go check your fridge, and follow for more."}],
     caption="The pack date is the day of the year the eggs were packed (USDA AMS). Sell-by dates are optional; if "
             "present, max 30 days after packing (USDA FSIS).",
     cta="Check your fridge and follow for more.",
     claims=[claim("pack", "pack date", "definition", S["ams_qa"]), claim("sell", "sell-by", "definition", S["fsis_eggs"])])

post(id="e06-organic-porch", evergreen=True, priority=3, format="reel", series="evergreen",
     topic="Organic eggs and outdoor access",
     hooks=[H("myth", "A porch doesn't count as outdoors for organic hens.", "A porch isn't outdoors"),
            H("question", "Do organic hens actually go outside?", "Do organic hens go outside?"),
            H("number", "Organic eggs: one rule that changed.", "One organic rule changed")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "USDA organic rule for hens"},
         {"visual": "fact", "screen": "Year-round outdoor access", "say": "USDA organic hens must have outdoor access all year."},
         {"visual": "fact", "screen": "Porches don't count", "sub": "Farms certified before 2025: space rules by Jan 2029",
          "say": "Under the newer rule, a covered porch doesn't count. Older farms have until 2029 for the space rules."},
         {"visual": "cta", "screen": "Follow for more label breakdowns", "sub": FOLLOW, "say": "Follow for more label breakdowns."}],
     caption="USDA organic hens: year-round outdoor access; porches don't count as outdoor space (OLPS).",
     cta="Follow for more label breakdowns.",
     claims=[claim("olps", "OLPS", "definition", S["olps_fr"], S["olps_fact"])])

# =========================================================== VIDEO VERSIONS OF THE NEW FORMATS (John, Dec 4: "posted sooner")
# Narrated Reels built from the viral carousel looks (guess the price, wtf is, myth vs fact).
# Each shot is a full slide; the voice and synced captions run underneath.
PB_COLS = [
    {"name": "H-E-B Natural 7g Protein Creamy", "size": "16 oz jar", "price": "$1.95", "unit": "$0.12 / oz", "count": 5,
     "ingredients": ["Peanuts", "Cane Sugar", "Palm Oil", "Salt", "Molasses"]},
    {"name": "Jif Creamy", "size": "16 oz jar", "price": "$2.98", "unit": "$0.19 / oz", "count": 6,
     "ingredients": ["Roasted Peanuts", "Sugar", "Contains 2% or less of:", "  Molasses",
                     "  Fully Hydrogenated Vegetable Oils (Rapeseed and Soybean)", "  Mono and Diglycerides", "  Salt"]}]
BU_COLS = [
    {"name": "H-E-B Sweet Cream Salted Butter", "size": "4 sticks, 1 lb", "price": "$3.58",
     "unit": "$0.22 / oz · price cut", "count": 2, "ingredients": ["Pasteurized Cream", "Salt"]},
    {"name": "I Can't Believe It's Not Butter! Original", "size": "15 oz tub", "price": "$3.97", "unit": "$0.26 / oz",
     "count": 8, "ingredients": ["Water", "Good Oils (Soybean, Palm Kernel, Palm)", "Salt", "Lecithin (Soy)",
                                 "Natural Flavors", "Lactic Acid", "Vitamins (E, D2, A, B12)", "Beta Carotene (Color)"]}]


def hidden(cols):
    """The guess shot: same cards with the prices covered."""
    return [dict(c, price="$?.??", unit="Guess first") for c in cols]


def winner(cols, i):
    return [dict(c, hi=(k == i)) for k, c in enumerate(cols)]


post(id="v01-guess-pb-jar", day=3, slot="A", format="reel", series="smart_tip",
     topic="Guess the price: H-E-B Natural vs Jif creamy peanut butter",
     hooks=[H("question", "Same size jar. One costs a dollar more. Guess which.", "Guess which jar costs $1 more"),
            H("number", "Two 16 ounce jars. A $1.03 difference.", "16 oz vs 16 oz: $1.03 apart"),
            H("local", "Austin H-E-B peanut butter price check.", "Austin H-E-B price check")],
     chosen_hook=0,
     beats=[
         {"visual": "slide", "say": "", "screen": "",
          "slide": {"type": "photo_title", "title": "", "sub": "H-E-B Natural vs Jif Creamy", "photo_query": None}},
         {"visual": "slide", "slide": {"type": "labels", "title": "Guess the price", "products": hidden(PB_COLS),
                                       "source": "H-E-B SoCo online prices, Dec 4, 2026"},
          "say": "H-E-B Natural or Jif. Both sixteen ounces at the South Congress H-E-B. Pause and guess."},
         {"visual": "slide", "slide": {"type": "labels", "title": "12¢ vs 19¢ an ounce", "products": winner(PB_COLS, 0),
                                       "source": "H-E-B SoCo online prices, Dec 4, 2026. Prices change."},
          "say": "Jif is $2.98. H-E-B Natural is $1.95. That's $1.03 back on every jar."},
         {"visual": "slide", "slide": {"type": "text", "title": "Now read the back",
                                       "body": "Both start with peanuts and sugar. Jif adds fully hydrogenated oils and "
                                               "mono and diglycerides. H-E-B Natural adds palm oil.",
                                       "source": "Ingredients in label order, by weight (21 CFR 101.4)"},
          "say": "Both start with peanuts and sugar. Jif adds hydrogenated oils. The H-E-B jar adds palm oil."},
         {"visual": "cta", "screen": "Comment the next aisle to compare", "sub": FOLLOW,
          "say": "Did you guess right? Comment the next aisle we should compare."}],
     caption="Guess first, then check: H-E-B Natural Creamy $1.95 vs Jif Creamy $2.98, both 16 oz (12¢ vs 19¢ an ounce).\n\n"
             "Online prices for H-E-B SoCo, checked Dec 4, 2026. They change and vary by store.",
     cta="Comment the next aisle we should compare.",
     first_comment="Sources: heb.com listings for the SoCo store, checked Dec 4, 2026. Ingredient order: 21 CFR 101.4.",
     claims=[claim("pb_price", "H-E-B Natural $1.95 ($0.12/oz) vs Jif $2.98 ($0.19/oz), 16 oz each",
                   "price", S4["heb_pb"], S4["jif"]),
             claim("pb_ingr", "Ingredient lists in label order", "general", S4["heb_pb"], S4["jif"]),
             claim("order", "Ingredients listed by weight, most first", "definition", S4["cfr_order"])])

post(id="v02-wtf-is-free-range", day=4, slot="A", format="reel", series="label_breakdown",
     topic="wtf is free-range (USDA definition)",
     hooks=[H("question", "wtf is free-range, actually?", "wtf is free-range"),
            H("myth", "Free-range hens don't have to spend any set time outside.", "No set time outside"),
            H("warning", "Paying extra for free-range? Watch this first.", "Paying extra for free-range?")],
     chosen_hook=0,
     beats=[
         {"visual": "slide", "say": "", "screen": "",
          "slide": {"type": "photo_title", "style": "wtf", "title": "", "photo_query": "chickens farm"}},
         {"visual": "slide", "slide": {"type": "myth_fact", "myth": "Free-range hens live outside",
                                       "fact": "USDA: cage-free hens with access to the outdoors",
                                       "myth_query": "hens farm", "fact_query": "chicken barn",
                                       "source": "USDA AMS shell egg Q&A"},
          "say": "For USDA-graded eggs, free-range means cage-free hens with access to the outdoors."},
         {"visual": "slide", "slide": {"type": "text", "title": "USDA doesn't say",
                                       "body": "How big the outdoor area is. How long the hens spend out there.",
                                       "source": "USDA AMS; FSIS notice, Sept 10, 2024"},
          "say": "USDA doesn't set how much outdoor space, or how much time."},
         {"visual": "slide", "slide": {"type": "text", "title": "Look for a certifier",
                                       "body": "A third-party seal on the carton tells you whose rules apply."},
          "say": "So look for a third-party certifier on the carton."},
         {"visual": "cta", "screen": "Send this to whoever buys the eggs", "sub": FOLLOW,
          "say": "Send this to whoever buys the eggs at your house."}],
     caption="Free-range = cage-free + access to the outdoors during the laying cycle (USDA). USDA sets no minimum "
             "outdoor space or time, so a third-party certifier tells you more than the word alone.",
     cta="Send this to whoever buys the eggs.",
     first_comment="Sources: USDA AMS shell egg Q&A; USDA blog on cage-free and free-range; FSIS Federal Register notice, "
                   "Sept 10, 2024. Checked Dec 2, 2026.",
     claims=[claim("fr", "Free-range = cage-free + outdoor access during laying cycle", "definition", S["ams_qa"], S["usda_blog"]),
             claim("nomin", "No USDA minimum outdoor space or time", "definition", S["fr_2024"], S["ams_qa"])])

post(id="v03-four-label-myths", day=28, slot="A", format="reel", series="label_breakdown",
     topic="Four more grocery label myths, corrected with USDA sources",
     hooks=[H("number", "Four grocery labels that fool a lot of people. Number two is sneaky.", "4 label myths in 30 seconds"),
            H("myth", "'Fresh' chicken doesn't mean what you think.", "'Fresh' isn't what you think"),
            H("question", "How many of these did you believe?", "How many did you believe?")],
     chosen_hook=0,
     beats=[
         {"visual": "slide", "say": "", "screen": "",
          "slide": {"type": "photo_title", "title": "", "sub": "Corrected with USDA sources", "photo_query": "supermarket"}},
         {"visual": "slide", "slide": {"type": "myth_fact", "myth": "Cage-free hens go outside",
                                       "fact": "Cage-free hens roam inside the barn. Outdoor access isn't required.",
                                       "myth_query": "hens farm", "fact_query": "chicken barn",
                                       "source": "USDA AMS shell egg Q&A"},
          "say": "One. Cage-free? Inside a barn. They never have to go outside."},
         {"visual": "slide", "slide": {"type": "myth_fact", "myth": "\"Fresh\" chicken was packed today",
                                       "fact": "\"Fresh\" means it was never below 26°F.",
                                       "myth_query": "raw chicken", "fact_query": "thermometer",
                                       "source": "USDA FSIS, Meat and Poultry Labeling Terms"},
          "say": "Two. Fresh chicken. It just means it never went below twenty-six degrees. Nothing about when it was packed."},
         {"visual": "slide", "slide": {"type": "myth_fact", "myth": "\"Product of USA\" just means packed here",
                                       "fact": "Since 2026: born, raised, slaughtered and processed in the US.",
                                       "myth_query": "meat counter", "fact_query": "cattle ranch",
                                       "source": "USDA FSIS final rule, Mar 18, 2024"},
          "say": "Three. Product of USA on meat? As of 2026, it means born, raised, slaughtered and processed here. All of it."},
         {"visual": "slide", "slide": {"type": "myth_fact", "myth": "Best if Used By is a safety date",
                                       "fact": "It's about best flavor or quality, not safety.",
                                       "myth_query": "food packaging", "fact_query": "refrigerator food",
                                       "source": "USDA FSIS, Food Product Dating"},
          "say": "And four. Best if used by. That's flavor and quality... not safety."},
         {"visual": "cta", "screen": "Which one got you?", "sub": FOLLOW,
          "say": "Okay, which number got you?"}],
     caption="Four label myths, corrected:\n1. Cage-free hens roam inside a barn; outdoor access isn't required (USDA AMS).\n"
             "2. 'Fresh' poultry has never been below 26°F (FSIS).\n3. Since Jan 1, 2026, 'Product of USA' on meat, poultry "
             "and eggs means born, raised, slaughtered and processed in the US (FSIS).\n4. 'Best if Used By' is about "
             "flavor or quality, not safety (FSIS).",
     cta="Comment the number that got you.",
     first_comment="Sources: USDA AMS shell egg Q&A; FSIS Meat and Poultry Labeling Terms; Federal Register Mar 18, 2024; "
                   "FSIS Food Product Dating. Checked Dec 2 to 3, 2026.",
     claims=[claim("cf", "Cage-free: indoors, no outdoor requirement", "definition", S["ams_qa"]),
             claim("fresh", "'Fresh' poultry never below 26F", "definition", S3["terms"]),
             claim("pusa", "Product of USA = born, raised, slaughtered, processed in US; from Jan 1, 2026", "definition", S3["pusa"]),
             claim("bibu", "Best if Used By = quality, not safety", "definition", S3["dating"])])

post(id="v04-wtf-organic-eggs", day=29, slot="A", format="reel", series="label_breakdown",
     topic="wtf is USDA Organic on eggs",
     hooks=[H("question", "Okay, wtf does organic actually mean on eggs?", "wtf is organic"),
            H("myth", "Organic eggs aren't only about the feed.", "Organic isn't only the feed"),
            H("number", "Three rules behind the organic seal on eggs.", "3 rules behind the seal")],
     chosen_hook=0,
     beats=[
         {"visual": "slide", "say": "", "screen": "",
          "slide": {"type": "photo_title", "style": "wtf", "title": "", "photo_query": "eggs carton"}},
         {"visual": "slide", "slide": {"type": "myth_fact", "myth": "Organic just means organic feed",
                                       "fact": "Organic feed, no antibiotics, and outdoor access all year",
                                       "myth_query": "chicken barn", "fact_query": "hens farm",
                                       "source": "USDA AMS organic livestock requirements"},
          "say": "So that organic seal means three things. Organic feed, no antibiotics, and outdoor access, all year."},
         {"visual": "slide", "slide": {"type": "myth_fact", "myth": "A covered porch counts as outdoors",
                                       "fact": "Under the newer USDA rule, porches don't count.",
                                       "myth_query": "chicken barn", "fact_query": "hens farm",
                                       "source": "USDA OLPS fact sheet"},
          "say": "And here's the part most people miss. Under the newer rule, a covered porch doesn't count as outdoors."},
         {"visual": "slide", "slide": {"type": "text", "title": "Older farms get time",
                                       "body": "Layer farms certified before 2025 have until Jan 2, 2029 for the outdoor space rules.",
                                       "source": "Federal Register, Nov 2, 2023 (OLPS final rule)"},
          "say": "But farms certified before 2025? They get until 2029 to catch up on space."},
         {"visual": "cta", "screen": "Save this for your next egg run", "sub": FOLLOW,
          "say": "Save this for your next egg run."}],
     caption="USDA Organic on eggs: 100% organic feed, no antibiotics, year-round outdoor access. Under the newer rule, "
             "porches don't count as outdoors; layer farms certified before 2025 have until Jan 2, 2029 for the space rules.",
     cta="Save this for your next egg run.",
     first_comment="Sources: USDA AMS organic livestock requirements; OLPS fact sheet; Federal Register Nov 2, 2023. "
                   "Checked Dec 2, 2026.",
     claims=[claim("org", "Organic layers: organic feed, no antibiotics, year-round outdoor access", "definition", S["org_req"], S["olps_fact"]),
             claim("porch", "Porches don't count as outdoors", "definition", S["olps_fact"]),
             claim("2029", "Layer farms certified before 2025 have until Jan 2, 2029", "definition", S["olps_fr"])])

post(id="v05-guess-butter", day=7, slot="A", format="reel", series="smart_tip",
     topic="Guess the price: H-E-B butter vs I Can't Believe It's Not Butter",
     hooks=[H("question", "Okay, I need to talk about butter.", "Guess which costs less"),
            H("myth", "The spread isn't the cheap option right now.", "The spread isn't cheaper"),
            H("number", "2 ingredients vs 8. Guess the price.", "2 ingredients vs 8")],
     chosen_hook=0,
     beats=[
         {"visual": "slide", "say": "", "screen": "",
          "slide": {"type": "photo_title", "title": "", "sub": "H-E-B salted butter vs I Can't Believe It's Not Butter!",
                    "photo_query": "butter"}},
         {"visual": "slide", "slide": {"type": "labels", "title": "Guess the price", "products": hidden(BU_COLS),
                                       "source": "H-E-B SoCo online prices, Dec 4, 2026"},
          "say": "So I looked up the South Congress H-E-B, and... the tub of I Can't Believe It's Not Butter? It's the pricier one."},
         {"visual": "slide", "slide": {"type": "labels", "title": "22¢ vs 26¢ an ounce", "products": winner(BU_COLS, 0),
                                       "source": "H-E-B SoCo online prices, Dec 4, 2026; butter on a price cut, was $3.98."},
          "say": "Three ninety-seven, for fifteen ounces. A whole pound of real H-E-B butter? Three fifty-eight. Okay, it's on a price cut, but still."},
         {"visual": "slide", "slide": {"type": "text", "title": "Read the first ingredient",
                                       "body": "The butter starts with cream. The spread starts with water, then oils.",
                                       "source": "Ingredients in label order, by weight (21 CFR 101.4)"},
          "say": "And flip them over. The butter starts with cream. The spread starts with... water."},
         {"visual": "cta", "screen": "Comment what we compare next", "sub": FOLLOW,
          "say": "So which one's in your fridge right now?"}],
     caption="H-E-B Sweet Cream Salted Butter: $3.58 on a price cut (was $3.98), 22¢ an ounce, 2 ingredients. "
             "I Can't Believe It's Not Butter! Original: $3.97, 26¢ an ounce, 8 ingredients.\n\n"
             "Online prices for H-E-B SoCo, checked Dec 4, 2026. They change and vary by store.",
     cta="Comment what we should compare next.",
     first_comment="Sources: heb.com listings for the SoCo store, checked Dec 4, 2026. Ingredient order: 21 CFR 101.4.",
     claims=[claim("bu_price", "Butter $3.58 price cut, was $3.98 ($0.22/oz) vs spread $3.97 ($0.26/oz)", "price", S4["heb_butter"], S4["icbinb"]),
             claim("bu_ingr", "Ingredient lists in label order", "general", S4["heb_butter"], S4["icbinb"]),
             claim("order", "Ingredients listed by weight, most first", "definition", S4["cfr_order"])])


# =========================================================== PRICE VIDEOS FROM STORE WEBSITES (John approved Dec 4, 9:22 PM CT)
# Online prices with an Austin store selected on each site, read Dec 4, 2026 about 9:30 to 9:50 PM CT.
# Target's site would not load, so it isn't in the comparison.
C5 = "2026-12-04"
HEBU = "https://www.heb.com/product-detail/"
WMU = "https://www.walmart.com/ip/"
S5 = {
    "heb_cart": src(HEBU + "jif-creamy-peanut-butter-16-oz/116561", "retailer_listing",
                    "heb.com, store SoCo H-E-B (Austin), Dec 4 2026 ~9:40 PM CT: Jif Creamy 16 oz $2.98; Vital Farms Pasture "
                    "Raised Large Brown Eggs 12 ct $6.57 price cut (reg $7.46) [/2091628]; Horizon Organic Whole Milk 1/2 gal "
                    "$5.98 [/946515]; H-E-B Whole Milk 1 gal $3.99 [/314130]; Fresh Bunch of Bananas $0.50/lb [/377497]", C5),
    "wm_cart": src(WMU + "Jif-Creamy-Peanut-Butter-16-Ounce-Jar/777839120", "retailer_listing",
                   "walmart.com, store Austin E Ben White Blvd Supercenter (78741), Dec 4 2026 ~9:45 PM CT, online price: Jif "
                   "Creamy 16 oz $2.98; Vital Farms Pasture Raised Large Brown 12 ct $6.57 [/115864065]; Horizon Organic Whole "
                   "Milk 64 fl oz $5.96 [/10309701]; Great Value Whole Milk 1 gal $3.74 [/10450114]; Fresh Banana $0.50/lb "
                   "[/44390948]", C5),
    "cm_cart": src("https://www.centralmarket.com/search?q=jif", "retailer_listing",
                   "centralmarket.com, pickup store Austin North Lamar, Dec 4 2026 ~9:40 PM CT: Jif Creamy 16 oz $2.98; Vital "
                   "Farms Pasture Raised Large Brown 12 ct $7.46; Horizon Organic Whole Milk 1/2 gal $5.98; H-E-B Whole Milk "
                   "1 gal $3.89; Fresh Bunch of Bananas $0.55/lb", C5),
    "heb_protein": src(HEBU + "h-e-b-pinto-beans-32-oz/127789", "retailer_listing",
                       "heb.com SoCo H-E-B, Dec 4 2026 ~9:50 PM CT, price and Nutrition Facts on each listing: H-E-B Pinto "
                       "Beans 32 oz $2.25, 26 servings x 7 g protein; H-E-B Lentils 16 oz $1.92 [/123894], 13 x 8 g; H-E-B "
                       "Natural 7g Protein Creamy PB 16 oz $1.95 [/8918546], 14 x 7 g; H-E-B Whole Milk 1 gal $3.99 [/314130], "
                       "16 x 8 g; H-E-B Grade AA Cage Free Large White Eggs 12 ct $2.86 [/325137], 12 x 6 g; H-E-B Chunk "
                       "Light Tuna in Water 5 oz $1.00 [/6412035], 1 x 23 g; H-E-B Natural Boneless Chicken Breasts avg "
                       "2.85 lb $14.22 ($4.99/lb) [/1767797], 4 oz serving x 24 g; Chobani 16g Protein Non Fat Plain Greek "
                       "Yogurt 32 oz $5.97 [/1502146], 5 x 16 g", C5),
}
CART_SRC = "Online prices, Dec 4, 2026: H-E-B SoCo, Walmart E Ben White, Central Market N Lamar. Prices change."
CART = {"type": "cart", "title": "Same cart, 3 Austin stores", "stores": ["H-E-B SoCo", "Walmart Ben White", "Central Market N Lamar"],
        "rows": [{"item": "Jif Creamy, 16 oz", "prices": ["$2.98", "$2.98", "$2.98"]},
                 {"item": "Vital Farms pasture-raised eggs, 12", "prices": ["$6.57", "$6.57", "$7.46"]},
                 {"item": "Horizon Organic whole milk, 1/2 gal", "prices": ["$5.98", "$5.96", "$5.98"]},
                 {"item": "Store-brand whole milk, 1 gal", "prices": ["$3.99", "$3.74", "$3.89"]},
                 {"item": "Bananas, 1 lb", "prices": ["$0.50", "$0.50", "$0.55"]}],
        "totals": ["$20.02", "$19.75", "$20.86"], "source": CART_SRC}


def cart(show, totals=False, title=None):
    return dict(CART, show=show, show_totals=totals, **({"title": title} if title else {}))


post(id="v06-same-cart-3-stores", day=6, slot="A", format="reel", series="smart_tip",
     topic="Same 5-item cart at H-E-B SoCo, Walmart Ben White and Central Market North Lamar",
     hooks=[H("question", "I put the same five groceries in three Austin carts. Guess who won.", "Same cart, 3 Austin stores"),
            H("number", "Five groceries, three stores, $1.11 apart.", "5 items, 3 stores, $1.11 apart"),
            H("local", "H-E-B, Walmart or Central Market: who wins this cart?", "H-E-B vs Walmart vs Central Market")],
     chosen_hook=0,
     beats=[
         {"visual": "slide", "say": "", "screen": "",
          "slide": {"type": "photo_title", "title": "", "sub": "H-E-B vs Walmart vs Central Market", "photo_query": "grocery cart"}},
         {"visual": "slide", "slide": cart(0, title="Guess the cheapest store"),
          "say": "South Congress H-E-B, the Ben White Walmart, and Central Market on North Lamar. Same five items, online prices."},
         {"visual": "slide", "slide": cart(2),
          "say": "Jif? Two ninety-eight everywhere. Vital Farms eggs, six fifty-seven at H-E-B and Walmart... seven forty-six at Central Market."},
         {"visual": "slide", "slide": cart(5),
          "say": "Walmart wins milk by a few cents. Bananas, fifty cents a pound at both big stores."},
         {"visual": "slide", "slide": cart(5, totals=True),
          "say": "So the totals. Walmart, nineteen seventy-five. H-E-B, twenty oh two. Central Market, twenty eighty-six. Honestly? A dollar eleven apart."},
         {"visual": "slide", "slide": {"type": "text", "title": "H-E-B milk, cheaper at Central Market",
                                       "body": "The same H-E-B gallon was $3.89 at Central Market North Lamar and $3.99 at H-E-B SoCo.",
                                       "source": CART_SRC},
          "say": "Oh, and the funny part. H-E-B's own gallon of milk was ten cents cheaper at Central Market than at H-E-B."},
         {"visual": "cta", "screen": "Comment your store and what to add", "sub": FOLLOW,
          "say": "Where do you shop? Tell me what to add to the cart."}],
     caption="Same 5 items, online prices with an Austin store picked on each site (Dec 4, 2026, about 9:40 PM):\n"
             "Jif Creamy 16 oz: $2.98 / $2.98 / $2.98\nVital Farms pasture-raised eggs 12: $6.57 / $6.57 / $7.46\n"
             "Horizon Organic whole milk 1/2 gal: $5.98 / $5.96 / $5.98\nStore-brand whole milk gal: $3.99 / $3.74 / $3.89\n"
             "Bananas 1 lb: $0.50 / $0.50 / $0.55\nTotal: H-E-B SoCo $20.02, Walmart E Ben White $19.75, Central Market "
             "N Lamar $20.86.\n\nWalmart shows its online price. H-E-B's eggs were on a price cut. Prices change.",
     cta="Comment your store and what we should add.",
     first_comment="Sources: heb.com (SoCo H-E-B), walmart.com (Austin E Ben White Blvd Supercenter), centralmarket.com "
                   "(Austin North Lamar), checked Dec 4, 2026. Target's site didn't load.",
     claims=[claim("cart", "Five-item cart prices at three Austin stores", "price", S5["heb_cart"], S5["wm_cart"], S5["cm_cart"])])

TIER = {"type": "tier", "title": "Cheapest protein at H-E-B", "sub": "Cost per 20 g of protein, from the label",
        "rows": [{"tier": "S", "items": [{"name": "Dry pinto beans", "value": "25¢"}]},
                 {"tier": "A", "items": [{"name": "Dry lentils", "value": "37¢"}, {"name": "Peanut butter", "value": "40¢"}]},
                 {"tier": "B", "items": [{"name": "Whole milk", "value": "62¢"}, {"name": "Eggs", "value": "79¢"},
                                         {"name": "Canned tuna", "value": "87¢"}]},
                 {"tier": "C", "items": [{"name": "Chicken breast", "value": "$1.04"}]},
                 {"tier": "D", "items": [{"name": "Greek yogurt", "value": "$1.49"}]}],
        "source": "H-E-B SoCo online prices and Nutrition Facts, Dec 4, 2026. Price only, not a health ranking."}


def tier(show):
    return dict(TIER, show=show)


post(id="v07-protein-tier-list", day=5, slot="A", format="reel", series="smart_tip",
     topic="Cost per 20 g of protein at H-E-B SoCo, tier list",
     hooks=[H("question", "Okay, chicken breast is not the cheap protein I thought it was.", "Cheapest protein at H-E-B"),
            H("number", "25 cents vs $1.49 for the same 20 grams of protein.", "25¢ vs $1.49, same protein"),
            H("myth", "Chicken breast lands in C tier on price.", "Chicken lands in C tier")],
     chosen_hook=0,
     beats=[
         {"visual": "slide", "say": "", "screen": "",
          "slide": {"type": "photo_title", "title": "", "sub": "Cost per 20 g of protein, H-E-B SoCo", "photo_query": "beans lentils"}},
         {"visual": "slide", "slide": tier(0),
          "say": "I looked up eight protein foods at the South Congress H-E-B and did the math on twenty grams each."},
         {"visual": "slide", "slide": tier(1),
          "say": "Top tier? Dry pinto beans. Twenty grams of protein for... twenty-five cents. Like, what."},
         {"visual": "slide", "slide": tier(2),
          "say": "Lentils and peanut butter right behind, thirty-seven and forty cents."},
         {"visual": "slide", "slide": tier(3),
          "say": "Milk, eggs, canned tuna? All under ninety cents."},
         {"visual": "slide", "slide": tier(5),
          "say": "And chicken breast... a dollar four. C tier. Greek yogurt's down at a dollar forty-nine."},
         {"visual": "cta", "screen": "Price only. Comment what to rank next", "sub": FOLLOW,
          "say": "This is just price, not health. So what should I rank next?"}],
     caption="Cost per 20 g of protein at H-E-B SoCo, from each listing's price and Nutrition Facts (Dec 4, 2026):\n"
             "S: dry pinto beans 25¢\nA: dry lentils 37¢, peanut butter 40¢\nB: whole milk 62¢, eggs 79¢, canned tuna 87¢\n"
             "C: chicken breast $1.04\nD: plain Greek yogurt $1.49\n\nH-E-B brands except Chobani yogurt. Beans and lentils "
             "use the dry label serving. This ranks price only, not nutrition overall. Prices change.",
     cta="Comment what we should rank next.",
     first_comment="Sources: heb.com listings for the SoCo store, price and Nutrition Facts panel, checked Dec 4, 2026.",
     claims=[claim("protein", "Cost per 20 g protein for eight H-E-B items", "price", S5["heb_protein"])])


# =========================================================== VIRAL FORMATS FROM JOHN'S SCREENSHOTS (Dec 5)
# (a) exposé carousel: bold all-caps text over darkened stock photos. Our own wording, sourced, no fear claims.
# (b) ingredient bowls: one drawn bowl per ingredient, in label order. Real products only; the
#     "homemade" side is a basic recipe, labelled as one, with no historical date.
S6 = {
    "fsis_yolk": src("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/eggs/shell-eggs-farm-table",
                     "standard", "FSIS Shell Eggs from Farm to Table: yolk color varies in shades of yellow depending on "
                     "the hen's diet (marigold petals, yellow corn); artificial color additives are not permitted in eggs", C5),
    "ams_nutr": src("https://www.ams.usda.gov/publications/qa-shell-eggs", "standard",
                    "USDA AMS shell egg Q&A: USDA does not have definitive scientific data stating a nutritional difference "
                    "in egg nutrition due to hen housing", C5),
    "heb_eggs": src("https://www.heb.com/search?q=eggs", "retailer_listing",
                    "heb.com, store SoCo H-E-B (Austin), Dec 4 2026 ~9:30 PM CT: Sunups Grade A Large White Eggs 12 ct $1.46 "
                    "($0.12/ct); H-E-B Grade AA Cage Free Large White 12 ct $2.86 [/325137]; Vital Farms Pasture Raised Large "
                    "Brown 12 ct price cut $6.57, was $7.46", C5),
}
EGG_PHOTOS = ["eggs carton", "chicken barn", "hens farm", "hens farm", "eggs basket", "egg yolk", "eggs", "eggs carton", "eggs"]


def ex(text, q, kicker="", source="", big=False):
    return {"type": "expose", "text": text, "kicker": kicker, "photo_query": q, "source": source, "big": big}


post(id="v09-egg-label-expose", day=5, slot="B", format="carousel", series="label_breakdown",
     topic="What cage-free, free-range, pasture-raised and organic egg labels guarantee",
     hooks=[H("myth", "Your egg carton is promising less than you think", "Your egg carton promises less than you think"),
            H("question", "Cage-free, free-range, pasture-raised: what do they guarantee?"),
            H("number", "$1.46 to $6.57 a dozen at one Austin H-E-B")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         ex("Your egg carton promises less than you think", "eggs carton", big=True),
         ex("Cage-free means the hens live inside a barn. They can move around. Nothing requires them to ever go outside.",
            "chicken barn", "Cage-free", "USDA AMS shell egg Q&A"),
         ex("Free-range adds access to the outdoors. USDA sets no minimum for how much time or space.",
            "hens farm", "Free-range", "USDA AMS Q&A; FSIS notice, Sept 2024"),
         ex("Pasture-raised has no USDA definition. 108 sq ft per hen is Certified Humane's standard. It is not a law. "
            "Look for the certifier's logo.", "hens farm", "Pasture-raised", "FSIS notice, Sept 2024; Certified Humane"),
         ex("Organic means organic feed, no antibiotics and outdoor access all year. A covered porch doesn't count as outdoors.",
            "eggs basket", "Organic", "USDA organic rules (OLPS)"),
         ex("A deep orange yolk doesn't prove the hen lived outside. Yolk color mostly comes from her feed, like corn or "
            "marigold petals. Added colors aren't allowed in eggs.", "egg yolk", "Yolk color myth", "USDA FSIS"),
         ex("USDA says it has no definitive data showing a nutrition difference based on how hens are housed.",
            "eggs", "Nutrition", "USDA AMS shell egg Q&A"),
         ex("One dozen at H-E-B SoCo: $1.46 for basic Grade A. $2.86 cage-free. $6.57 pasture-raised on sale.",
            "eggs carton", "Same store, same night", "heb.com SoCo online prices, Dec 4, 2026. Prices change."),
         ex("Pay for the promise you care about. Check the carton for a certifier. Save this for your next egg run.",
            "eggs", "Before you buy", big=True)],
     caption="Egg labels, what each one actually requires:\n"
             "Cage-free: indoors, room to move, no outdoor requirement.\n"
             "Free-range: outdoor access, no USDA minimum for time or space.\n"
             "Pasture-raised: no USDA definition. 108 sq ft per hen is Certified Humane's standard, not a law.\n"
             "Organic: organic feed, no antibiotics, year-round outdoor access (porches don't count).\n\n"
             "Yolk color mostly reflects feed. USDA has no definitive data on a nutrition difference by housing.\n\n"
             "H-E-B SoCo online, Dec 4, 2026: $1.46 Sunups Grade A, $2.86 H-E-B cage-free, $6.57 Vital Farms pasture-raised "
             "(price cut from $7.46). Prices change.",
     cta="Save this for your next egg run.",
     first_comment="Sources: USDA AMS shell egg Q&A; FSIS notice, Federal Register Sept 10, 2024; Certified Humane "
                   "pasture-raised standard; USDA organic livestock rules (OLPS fact sheet); FSIS Shell Eggs from Farm to "
                   "Table; heb.com SoCo listings checked Dec 4, 2026.",
     claims=[claim("cf", "Cage-free = indoor barn, no outdoor requirement", "definition", S["ams_qa"]),
             claim("fr", "Free-range = outdoor access, no USDA minimum", "definition", S["ams_qa"], S["fr_2024"]),
             claim("pr", "Pasture-raised has no USDA definition; 108 sq ft is Certified Humane's standard", "definition",
                   S["fr_2024"], S["ch_pasture"], S["ch_truth"]),
             claim("org", "Organic: organic feed, no antibiotics, year-round outdoor access, porches not outdoors",
                   "definition", S["org_req"], S["olps_fact"]),
             claim("yolk", "Yolk color depends on diet; artificial colors not permitted", "definition", S6["fsis_yolk"]),
             claim("nutr", "USDA has no definitive data on nutrition difference by housing", "definition", S6["ams_nutr"]),
             claim("eggprice", "Dozen prices at H-E-B SoCo: $1.46, $2.86, $6.57", "price", S6["heb_eggs"])])

JIF = ["Roasted peanuts", "Sugar", "Molasses", "Fully hydrogenated vegetable oils (rapeseed, soybean)",
       "Mono and diglycerides", "Salt"]
HEBN = ["Peanuts", "Cane sugar", "Palm oil", "Salt", "Molasses"]
BOWL_SRC = "Ingredients in label order from heb.com (H-E-B SoCo), Dec 4, 2026. Homemade = a basic recipe."

post(id="v10-bowls-peanut-butter", day=6, slot="B", format="carousel", series="label_breakdown",
     topic="Jif vs homemade vs H-E-B Natural peanut butter, every ingredient in its own bowl",
     hooks=[H("number", "Jif has 6 ingredients. Homemade needs 2.", "Jif: 6 ingredients. Homemade: 2."),
            H("question", "What's actually in a jar of Jif?"),
            H("local", "Austin H-E-B peanut butter, one bowl per ingredient")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "photo_title", "title": "", "sub": "Every ingredient in its own bowl", "photo_query": "peanuts"},
         {"type": "bowls", "title": "Store jar vs homemade",
          "sides": [{"tag": "STORE JAR", "name": "Jif Creamy, 16 oz", "items": JIF},
                    {"tag": "HOMEMADE", "name": "Basic recipe", "items": ["Peanuts", "Salt"]}],
          "source": BOWL_SRC},
         {"type": "bowls", "title": "Jif vs H-E-B Natural",
          "sides": [{"tag": "$2.98", "name": "Jif Creamy, 16 oz", "items": JIF},
                    {"tag": "$1.95", "name": "H-E-B Natural 7g Protein Creamy, 16 oz", "items": HEBN}],
          "source": "H-E-B SoCo online prices and ingredients, Dec 4, 2026. Prices change."},
         {"type": "text", "title": "Read the list top down",
          "body": "Labels list ingredients by weight, most first. On Jif, everything after sugar is under 2% "
                  "of the jar, grouped under \"Contains 2% or less of.\"",
          "source": "21 CFR 101.4"},
         {"type": "text", "title": "Homemade takes one step",
          "body": "Blend roasted peanuts in a food processor for a few minutes until smooth. Salt to taste.",
          "source": "A basic recipe, not a product"},
         {"type": "cta", "title": "What should we put in bowls next?", "body": "Comment a product. " + FOLLOW}],
     caption="Jif Creamy lists 6 ingredients: roasted peanuts, sugar, then under 2%: molasses, fully hydrogenated "
             "vegetable oils (rapeseed and soybean), mono and diglycerides, salt.\n"
             "H-E-B Natural 7g Protein Creamy lists 5: peanuts, cane sugar, palm oil, salt, molasses.\n"
             "A basic homemade version is peanuts and salt.\n\n"
             "H-E-B SoCo online, Dec 4, 2026: Jif 16 oz $2.98, H-E-B Natural 16 oz $1.95. Prices change. "
             "Bowls are drawn illustrations, one per ingredient, in label order.",
     cta="Comment what we should put in bowls next.",
     first_comment="Sources: heb.com listings for the SoCo store (Jif Creamy 16 oz, H-E-B Natural 7g Protein Creamy 16 oz), "
                   "checked Dec 4, 2026. Ingredient order rule: 21 CFR 101.4.",
     claims=[claim("pb_ingr", "Ingredient lists in label order", "general", S4["heb_pb"], S4["jif"]),
             claim("pb_price", "Jif $2.98 vs H-E-B Natural $1.95, 16 oz", "price", S4["heb_pb"], S4["jif"]),
             claim("order", "Ingredients listed by weight; 2% or less statement", "definition", S4["cfr_order"])])


# =========================================================== MORE OF JOHN'S FORMATS (Dec 5, "recreate the idea and make new ones")
# Cuts guide: labelled photo tiles with a price per lb (USDA weekly retail chicken ad report, South Central region,
# which includes Texas). Bowls: ingredient lists copied in label order from grocery listings (read Dec 5, 2026).
C6 = "2026-12-05"
S7 = {
    "usda_chx": src("https://www.ams.usda.gov/mnreports/AMS_2756.pdf", "price_report",
                    "USDA AMS Weekly Grocery Store Chicken Feature Activity, released Fri Dec 4, 2026, ads ending 11/28-12/10/2026, "
                    "South Central U.S. (AR,CO,KS,LA,MO,NM,OK,TX), conventional fresh, weighted avg advertised $/lb (stores): "
                    "Whole Bagged Fryer 1.30 (368); Breast Boneless/Skinless Regular 2.60 (129); Breast Tenders Regular 1.92 (35); "
                    "V-Cut Wings Regular 1.42 (138); Leg Quarters Regular 1.99 (68), 10 lbs or more 0.79 (59); Drumsticks Regular "
                    "1.19 (116); Thighs Regular 0.99 (62); Thighs Boneless/Skinless Regular 4.99 (68)", C6),
    "om_rb": src("https://foodlion.com/groceries/product/oscar-mayer-deli-fresh-slow-roasted-roast-beef-sliced-7-oz-pkg/152447",
                 "retailer_listing", "Oscar Mayer Deli Fresh Slow Roasted Roast Beef 7 oz ingredients: beef, water, cultured "
                 "dextrose*, contains less than 2% of salt, honey, cultured celery juice*, vinegar, sodium phosphates, cherry powder, "
                 "dried garlic, caramel color. Same list on bashas.instacart.com. Product also listed on heb.com (/753171)", C6),
    "kraft": src("https://www.kingsoopers.com/p/kraft-american-singles-16-count/0002100002373", "retailer_listing",
                 "Kraft Singles American 16 slices 12 oz ingredients: cheddar cheese (milk, cheese culture, salt, enzymes), whey, "
                 "milk, milk protein concentrate, milkfat, whey protein concentrate, sodium citrate, contains less than 2% of "
                 "calcium phosphate, salt, lactic acid, annatto and paprika extract (color), natamycin (a natural mold inhibitor), "
                 "enzymes, cheese culture, vitamin D3. Product also listed on heb.com (/1199858)", C6),
    "wonder": src("https://www.wegmans.com/shop/product/935104", "retailer_listing",
                  "Wonder Classic White 20 oz ingredients: unbleached enriched flour (wheat flour, malted barley flour, niacin, "
                  "reduced iron, thiamin mononitrate, riboflavin, folic acid), water, sugar, yeast, contains 2% or less of each: "
                  "calcium carbonate, wheat gluten, soybean oil, salt, dough conditioners (one or more of 11 listed), vinegar, "
                  "monocalcium phosphate, citric acid, cholecalciferol (vitamin D3), soy lecithin, calcium propionate (to retard "
                  "spoilage). Product also listed on heb.com (/2197279)", C6),
}
CHX_SRC = ("USDA weekly grocery ad report, Dec 4, 2026: average advertised price per lb, South Central US (incl. Texas), "
           "conventional fresh. Sale prices vary by store.")


def tile(label, q, price):
    return {"label": label, "photo_query": q, "price": price}


post(id="v11-chicken-cuts-prices", day=8, slot="B", format="carousel", series="smart_tip",
     topic="Complete chicken cuts guide with the average advertised price per lb in Texas-region grocery ads",
     hooks=[H("number", "Thighs 99¢/lb. Boneless thighs $4.99. Same bird."),
            H("question", "Which chicken cut is the cheapest per pound?"),
            H("local", "Every chicken cut, priced from this week's Texas-region grocery ads")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "gen_photo", "photo": "raw-chicken-cuts",
          "sub": "Average sale price per lb, Texas-region grocery ads"},
         {"type": "cuts", "title": "Complete Chicken", "heading": "Complete Chicken", "band": "Cuts Guide",
          "sub": "Average sale price per lb in this week's grocery ads, Texas region",
          "tiles": [tile("Whole chicken", "whole chicken raw", "$1.30"), tile("Breast (boneless)", "chicken breast raw", "$2.60"),
                    tile("Tenders", "chicken tenderloin", "$1.92"), tile("Wings", "chicken wings raw", "$1.42"),
                    tile("Thighs (bone-in)", "chicken thighs raw", "$0.99"), tile("Drumsticks", "chicken drumsticks raw", "$1.19"),
                    tile("Leg quarters", "chicken legs raw", "$1.99"), tile("Thighs (boneless)", "boneless chicken thighs", "$4.99")],
          "source": CHX_SRC},
         {"type": "tier", "title": "Cheapest to priciest, per lb", "sub": "Average advertised price, South Central US",
          "rows": [{"tier": "S", "items": [{"name": "Bone-in thighs", "value": "99¢"}]},
                   {"tier": "A", "items": [{"name": "Drumsticks", "value": "$1.19"}, {"name": "Whole chicken", "value": "$1.30"},
                                           {"name": "Wings", "value": "$1.42"}]},
                   {"tier": "B", "items": [{"name": "Tenders", "value": "$1.92"}, {"name": "Leg quarters", "value": "$1.99"}]},
                   {"tier": "C", "items": [{"name": "Boneless breast", "value": "$2.60"}]},
                   {"tier": "D", "items": [{"name": "Boneless thighs", "value": "$4.99"}]}],
          "show": 5, "source": CHX_SRC},
         {"type": "text", "title": "Bones are the discount",
          "body": "In this week's ads, bone-in thighs averaged 99¢ a pound and boneless thighs $4.99. "
                  "Big bags of leg quarters (10 lb or more) averaged 79¢.",
          "source": CHX_SRC},
         {"type": "text", "title": "These are sale prices",
          "body": "USDA averages the chicken prices that grocery stores advertise each week. Shelf prices can be higher. "
                  "H-E-B SoCo listed its Natural boneless breasts at $4.99/lb on Dec 4.",
          "source": "USDA AMS weekly retail chicken report; heb.com SoCo listing, Dec 4, 2026"},
         {"type": "cta", "title": "Want beef and pork next?", "body": "Comment BEEF or PORK. " + FOLLOW}],
     caption="Complete chicken cuts guide, with the average advertised price per lb from this week's grocery ads in USDA's "
             "South Central region (Texas plus seven nearby states):\n"
             "Bone-in thighs 99¢ · Drumsticks $1.19 · Whole chicken $1.30 · Wings $1.42 · Tenders $1.92 · Leg quarters $1.99 "
             "(10 lb+ bags 79¢) · Boneless breast $2.60 · Boneless thighs $4.99\n\n"
             "These are sale prices from store ads (USDA report released Dec 4, 2026), not shelf prices at every store.",
     cta="Comment BEEF or PORK for the next guide.",
     first_comment="Source: USDA AMS Weekly Grocery Store Chicken Feature Activity (report 2756), released Dec 4, 2026, "
                   "South Central U.S., conventional fresh, weighted average advertised price. H-E-B SoCo shelf price from "
                   "heb.com, Dec 4, 2026.",
     claims=[claim("chx", "Average advertised price per lb by cut, South Central US", "price", S7["usda_chx"]),
             claim("heb_breast", "H-E-B Natural boneless breast $4.99/lb at SoCo", "price", S5["heb_protein"])])

RB = ["Beef", "Water", "Cultured dextrose", "Salt", "Honey", "Cultured celery juice", "Vinegar", "Sodium phosphates",
      "Cherry powder", "Dried garlic", "Caramel color"]
post(id="v12-bowls-roast-beef", day=29, slot="B", format="carousel", series="label_breakdown",
     topic="Packaged deli roast beef vs home-roasted, every ingredient in its own bowl",
     hooks=[H("number", "Packaged roast beef: 11 ingredients. Home-roasted: 3.", "Roast beef: 11 ingredients vs 3"),
            H("question", "What's in a pack of deli roast beef?"),
            H("myth", "Roast beef isn't just beef")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "photo_title", "title": "", "sub": "Every ingredient in its own bowl", "photo_query": "roast beef"},
         {"type": "bowls", "title": "Lunch-meat pack vs home-roasted", "photos": True,
          "sides": [{"tag": "PACKAGED", "name": "Oscar Mayer Deli Fresh Slow Roasted, 7 oz", "items": RB},
                    {"tag": "HOMEMADE", "name": "Basic oven roast", "items": ["Beef", "Salt", "Black pepper"]}],
          "source": "Ingredients in label order from grocery listings, Dec 5, 2026. Homemade = a basic recipe."},
         {"type": "text", "title": "Two \"quality\" ingredients",
          "body": "The label marks cultured dextrose and cultured celery juice as \"ingredients to support quality.\" "
                  "Everything after water is under 2% of the pack.",
          "source": "Product label as listed online, Dec 5, 2026"},
         {"type": "text", "title": "Home-roasted takes one step",
          "body": "Salt and pepper a beef roast, roast it to the doneness you like, rest it, then slice thin.",
          "source": "A basic recipe, not a product"},
         {"type": "cta", "title": "What should we put in bowls next?", "body": "Comment a product. " + FOLLOW}],
     caption="Oscar Mayer Deli Fresh Slow Roasted Roast Beef lists 11 ingredients: beef, water, cultured dextrose, then under "
             "2%: salt, honey, cultured celery juice, vinegar, sodium phosphates, cherry powder, dried garlic, caramel color.\n"
             "A basic home roast is beef, salt and pepper.\n\nBowl photos are AI images, one per ingredient, in label order.",
     cta="Comment what we should put in bowls next.",
     first_comment="Source: Oscar Mayer Deli Fresh Slow Roasted Roast Beef 7 oz ingredient list as shown on grocery listings "
                   "(Food Lion, Bashas), checked Dec 5, 2026. The product is also sold at H-E-B. Order rule: 21 CFR 101.4.",
     claims=[claim("rb_ingr", "Ingredient list in label order", "general", S7["om_rb"]),
             claim("order", "Ingredients listed by weight; 2% or less statement", "definition", S4["cfr_order"])])

KS = ["Cheddar cheese", "Whey", "Milk", "Milk protein concentrate", "Milkfat", "Whey protein concentrate", "Sodium citrate",
      "Calcium phosphate", "Salt", "Lactic acid", "Annatto and paprika extract", "Natamycin",
      "Enzymes", "Cheese culture", "Vitamin D3"]
post(id="v13-bowls-kraft-singles", day=10, slot="B", format="carousel", series="better_swaps",
     topic="Kraft Singles vs the cheddar inside them, every ingredient in its own bowl",
     hooks=[H("number", "Kraft Singles: 15 ingredients. The cheddar inside: 4.", "Kraft Singles: 15 ingredients"),
            H("question", "Is a Kraft Single cheese?"),
            H("myth", "Kraft Singles start with real cheddar")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "gen_photo", "photo": "american-slices-vs-cheddar", "sub": "Every ingredient in its own bowl"},
         {"type": "bowls", "title": "Kraft Singles vs its cheddar",
          "sides": [{"tag": "THE SLICE", "name": "Kraft Singles American, 12 oz", "items": KS},
                    {"tag": "THE CHEDDAR", "name": "Listed inside the slice", "items": ["Milk", "Cheese culture", "Salt", "Enzymes"]}],
          "source": "Ingredients in label order from a grocery listing, Dec 5, 2026."},
         {"type": "text", "title": "Cheddar comes first",
          "body": "Cheddar is the first ingredient. Whey, milk, milk protein concentrate and milkfat come next, "
                  "then sodium citrate. Everything after that is under 2%.",
          "source": "Labels list ingredients by weight, most first (21 CFR 101.4)"},
         {"type": "text", "title": "A mold inhibitor, named",
          "body": "Natamycin sits near the end of the list. The label itself calls it \"a natural mold inhibitor.\"",
          "source": "Product label as listed online, Dec 5, 2026"},
         {"type": "cta", "title": "What should we put in bowls next?", "body": "Comment a product. " + FOLLOW}],
     caption="Kraft Singles American lists 15 ingredients. The first one is cheddar cheese, and the label lists what's in "
             "that cheddar: milk, cheese culture, salt, enzymes.\nAfter the cheddar: whey, milk, milk protein concentrate, "
             "milkfat, whey protein concentrate, sodium citrate, then under 2%: calcium phosphate, salt, lactic acid, annatto "
             "and paprika extract (color), natamycin, enzymes, cheese culture, vitamin D3.\n\nBowls are drawn "
             "illustrations, one per ingredient, in label order.",
     cta="Comment what we should put in bowls next.",
     first_comment="Source: Kraft Singles American 16 ct (12 oz) ingredient list as shown on a grocery listing (King Soopers), "
                   "checked Dec 5, 2026. The product is also sold at H-E-B. Order rule: 21 CFR 101.4.",
     claims=[claim("ks_ingr", "Ingredient list in label order", "general", S7["kraft"]),
             claim("order", "Ingredients listed by weight; 2% or less statement", "definition", S4["cfr_order"])])

WB = ["Enriched flour", "Water", "Sugar", "Yeast", "Calcium carbonate", "Wheat gluten", "Soybean oil", "Salt",
      "Dough conditioners", "Vinegar", "Monocalcium phosphate", "Citric acid", "Vitamin D3", "Soy lecithin",
      "Calcium propionate"]
post(id="v14-bowls-white-bread", day=11, slot="B", format="carousel", series="better_swaps",
     topic="Wonder Classic White vs a basic homemade loaf, every ingredient in its own bowl",
     hooks=[H("number", "Wonder bread: 15 ingredients. Homemade bread: 4.", "Wonder: 15 ingredients. Homemade: 4."),
            H("question", "What's in a loaf of Wonder bread?"),
            H("local", "Sandwich bread, one bowl per ingredient")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "gen_photo", "photo": "store-vs-homemade-white-loaf", "sub": "Every ingredient in its own bowl"},
         {"type": "bowls", "title": "Store loaf vs homemade",
          "sides": [{"tag": "STORE LOAF", "name": "Wonder Classic White, 20 oz", "items": WB},
                    {"tag": "HOMEMADE", "name": "Basic bread recipe", "items": ["Flour", "Water", "Yeast", "Salt"]}],
          "source": "Ingredients in label order from a grocery listing, Dec 5, 2026. Homemade = a basic recipe."},
         {"type": "text", "title": "One bowl hides 11",
          "body": "\"Dough conditioners\" on the label means one or more of 11 listed options, like DATEM, "
                  "sodium stearoyl lactylate and ascorbic acid.",
          "source": "Product label as listed online, Dec 5, 2026"},
         {"type": "text", "title": "Why the calcium propionate?",
          "body": "The label says it's there \"to retard spoilage.\" Homemade bread skips it and goes stale sooner.",
          "source": "Product label as listed online, Dec 5, 2026"},
         {"type": "cta", "title": "What should we put in bowls next?", "body": "Comment a product. " + FOLLOW}],
     caption="Wonder Classic White lists 15 ingredients (counting \"dough conditioners\" as one, though it can mean any of "
             "11): enriched flour, water, sugar, yeast, then 2% or less of calcium carbonate, wheat gluten, soybean oil, salt, "
             "dough conditioners, vinegar, monocalcium phosphate, citric acid, vitamin D3, soy lecithin, calcium propionate.\n"
             "A basic homemade loaf is flour, water, yeast and salt.\n\nBowls are drawn illustrations, one per ingredient, "
             "in label order.",
     cta="Comment what we should put in bowls next.",
     first_comment="Source: Wonder Classic White 20 oz ingredient list as shown on a grocery listing (Wegmans), checked Dec 5, "
                   "2026. The product is also sold at H-E-B. Order rule: 21 CFR 101.4.",
     claims=[claim("wb_ingr", "Ingredient list in label order", "general", S7["wonder"]),
             claim("order", "Ingredients listed by weight; 2% or less statement", "definition", S4["cfr_order"])])


# =========================================================== BETTER SWAPS (weekly, Saturday B; John approved Dec 5)
# Ingredient bowls, label decoding, or a swap with its Austin price. Label facts only: no health verdicts,
# no fear claims. Cookware posts only with a primary source (FDA, manufacturer). Prices from heb.com SoCo.
S8 = {
    "cmate": src("https://www.heb.com/product-detail/nestle-coffee-mate-liquid-coffee-creamer-original-flavor-32-oz/314187",
                 "retailer_listing", "heb.com, store SoCo H-E-B, Dec 5 2026 ~10:45 AM CT: Nestle Coffee Mate Liquid Coffee "
                 "Creamer Original 32 oz $3.98 ($0.12/oz), 1 Tbsp serving, about 63 servings; ingredients: water, corn syrup "
                 "solids, soybean oil, and less than 2% of micellar casein (a milk derivative), mono- and diglycerides, "
                 "dipotassium phosphate, natural flavor, carrageenan; description says non-dairy", C6),
    "hh": src("https://www.heb.com/product-detail/h-e-b-half-half-32-oz/583960", "retailer_listing",
              "heb.com, store SoCo H-E-B, Dec 5 2026 ~10:45 AM CT: H-E-B Half & Half 32 oz $2.54 ($0.08/oz); "
              "ingredients: Grade A Milk, Grade A Cream", C6),
}
CM = ["Water", "Corn syrup solids", "Soybean oil", "Micellar casein (milk derivative)", "Mono- and diglycerides",
      "Dipotassium phosphate", "Natural flavor", "Carrageenan"]
post(id="v15-swap-coffee-creamer", day=31, slot="B",
     verification_gaps=["Re-check prices on the store sites within 7 days of posting (last checked more than 7 days before this date)"], format="carousel", series="better_swaps",
     topic="Coffee-mate Original vs H-E-B half & half: ingredients and price at H-E-B SoCo",
     hooks=[H("number", "8 ingredients vs 2. The 2-ingredient one is cheaper.", "8 ingredients vs 2, and cheaper"),
            H("question", "What's actually in coffee creamer?"),
            H("local", "Austin H-E-B creamer swap, label vs label")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "photo_title", "title": "", "sub": "Coffee creamer vs half & half", "photo_query": "coffee cream"},
         {"type": "bowls", "title": "Creamer vs half & half", "photos": True,
          "sides": [{"tag": "$3.98", "name": "Coffee-mate Original, 32 oz", "items": CM},
                    {"tag": "$2.54", "name": "H-E-B Half & Half, 32 oz", "items": ["Grade A milk", "Grade A cream"]}],
          "source": "Ingredients in label order and prices from heb.com (H-E-B SoCo), Dec 5, 2026. Prices change."},
         {"type": "text", "title": "12¢ vs 8¢ an ounce",
          "body": "Same 32 oz size. Half & half is $1.44 less per carton at H-E-B SoCo this week.",
          "source": "heb.com SoCo online prices, Dec 5, 2026"},
         {"type": "text", "title": "\"Non-dairy\" with a milk ingredient",
          "body": "The listing calls Coffee-mate non-dairy. Its ingredient list includes micellar casein, which the "
                  "label itself calls \"a milk derivative.\"",
          "source": "Product listing, heb.com, Dec 5, 2026"},
         {"type": "cta", "title": "What should we swap next?", "body": "Comment a product. " + FOLLOW}],
     caption="Better swaps: coffee creamer.\nCoffee-mate Original 32 oz, $3.98 at H-E-B SoCo, lists 8 ingredients: water, corn "
             "syrup solids, soybean oil, then under 2%: micellar casein (a milk derivative), mono- and diglycerides, "
             "dipotassium phosphate, natural flavor, carrageenan.\nH-E-B Half & Half 32 oz, $2.54, lists 2: Grade A milk, "
             "Grade A cream.\n\nOnline prices for H-E-B SoCo, checked Dec 5, 2026. They change. Bowl photos are AI "
             "images, one per ingredient, in label order.",
     cta="Comment what we should swap next.",
     first_comment="Sources: heb.com listings for the SoCo store (Coffee-mate Original Liquid 32 oz, H-E-B Half & Half 32 oz), "
                   "checked Dec 5, 2026. Order rule: 21 CFR 101.4.",
     claims=[claim("cm_ingr", "Ingredient lists in label order", "general", S8["cmate"], S8["hh"]),
             claim("cm_price", "Coffee-mate $3.98 vs half & half $2.54, 32 oz", "price", S8["cmate"], S8["hh"]),
             claim("order", "Ingredients listed by weight; 2% or less statement", "definition", S4["cfr_order"])])


S9 = {
    "gat_publix": src("https://delivery.publix.com/store/publix/products/34848-gatorade-fruit-punch-thirst-quencher-20-fl-oz",
                      "retailer_listing", "Publix listing, Gatorade Thirst Quencher, Fruit Punch, 20 fl oz: ingredients Water, "
                      "Sugar, Dextrose, Citric Acid, Salt, Sodium Citrate, Monopotassium Phosphate, Modified Food Starch, Natural "
                      "Flavor, Glycerol Ester Of Rosin, Red 40, Caramel Color; serving 591 mL, 140 calories, sodium 270 mg, "
                      "34 g added sugars", C6),
    "gat_brook": src("https://www.brookshires.com/product/gatorade-thirst-quencher-fruit-punch-id-00052000328660/",
                     "retailer_listing", "Brookshire's (Texas grocer) listing, Gatorade Thirst Quencher Fruit Punch 20 fl oz: "
                     "same 12 ingredients in the same order", C6),
    "cfr_rosin": src("https://www.law.cornell.edu/cfr/text/21/172.735", "regulation",
                     "21 CFR 172.735(b): glycerol ester of rosin is used to adjust the density of citrus oils used in "
                     "preparing beverages; not over 100 ppm of the finished beverage", C6),
}
GI = ["Water", "Sugar", "Dextrose", "Citric acid", "Salt", "Sodium citrate", "Monopotassium phosphate",
      "Modified food starch", "Natural flavor", "Glycerol ester of rosin", "Red 40", "Caramel color"]
post(id="v16-inside-gatorade", day=15, slot="B", format="carousel", series="label_breakdown",
     topic="What's actually inside Gatorade Fruit Punch: 12 ingredients, one layer each, in label order",
     hooks=[H("number", "Gatorade Fruit Punch: 12 ingredients, one layer each", "12 ingredients, one layer each"),
            H("question", "What's actually inside a Gatorade?"),
            H("myth", "Sports drinks are just water and salt")],
     chosen_hook=1,
     slideshow=False,
     slides=[
         {"type": "inside", "heading": "what's actually inside:", "photos": True,
          "product": {"name": "Gatorade Thirst Quencher Fruit Punch", "size": "20 fl oz", "liquid": "#D8232A",
                      "cap": "#F47920"},
          "items": GI,
          "source": "Drawn bottle; ingredient photos are AI images. Layers follow label order (most first by "
                    "weight) and are equal size; the label gives no amounts."},
         {"type": "text", "title": "Water first, then two sugars",
          "body": "Water leads the list. Sugar and dextrose come next. Labels list ingredients by weight, most first.",
          "source": "Ingredient list from grocery listings, Dec 5, 2026; 21 CFR 101.4"},
         {"type": "text", "title": "The label numbers",
          "body": "One 20 oz bottle: 140 calories, 34 g added sugars, 270 mg sodium.",
          "source": "Nutrition facts from a grocery listing, Dec 5, 2026"},
         {"type": "text", "title": "Glycerol ester of rosin?",
          "body": "FDA rules allow it in drinks to adjust the density of citrus oils, at no more than 100 parts per "
                  "million of the finished drink.",
          "source": "21 CFR 172.735"},
         {"type": "cta", "title": "What should we look inside next?", "body": "Comment a product. " + FOLLOW}],
     caption="Gatorade Thirst Quencher Fruit Punch, 20 fl oz, lists 12 ingredients: water, sugar, dextrose, citric acid, "
             "salt, sodium citrate, monopotassium phosphate, modified food starch, natural flavor, glycerol ester of rosin, "
             "red 40, caramel color.\nPer bottle: 140 calories, 34 g added sugars, 270 mg sodium.\n\nThe bottle is drawn and the "
             "ingredient photos are AI images. Layers are equal size because the label gives no amounts.",
     cta="Comment what we should look inside next.",
     first_comment="Sources: Gatorade Fruit Punch 20 fl oz ingredient list and nutrition facts from grocery listings "
                   "(Publix; Brookshire's, Texas), checked Dec 5, 2026. Label order: 21 CFR 101.4. Glycerol ester of rosin: "
                   "21 CFR 172.735.",
     claims=[claim("gat_ingr", "Ingredient list in label order", "general", S9["gat_publix"], S9["gat_brook"]),
             claim("gat_nutr", "140 calories, 34 g added sugars, 270 mg sodium per bottle", "general", S9["gat_publix"]),
             claim("rosin", "Glycerol ester of rosin: density of citrus oils, max 100 ppm", "definition", S9["cfr_rosin"]),
             claim("order", "Ingredients listed by weight, most first", "definition", S4["cfr_order"])])


# =========================================================== @nourishing formats (Dec 5, John approved ranks 1-6)
KEYWORD_CTA = "Comment GUIDE and we'll reply with our free Austin grocery guide. No signup."


def tcap(hook, label, bullets, closer):
    """Caption template: hook line, 'N <label> worth knowing:', 'Label: one sentence' bullets, closing line."""
    lines = [hook, "", f"{len(bullets)} {label} worth knowing:"]
    lines += [f"• {k}: {v}" for k, v in bullets]
    return "\n".join(lines + ["", closer])


C7 = "2026-12-05"
HEB = "heb.com, store SoCo H-E-B, Dec 5 2026 ~2:20 PM CT: "
S10 = {
    "quaker": src("https://www.heb.com/product-detail/quaker-instant-oatmeal-original-10-ct/103484", "retailer_listing",
                  HEB + "Quaker Instant Oatmeal - Original, 10 ct, $2.97 ($0.30/ct); serving 1 packet (28g); ingredients "
                  "Whole Grain Oats, Calcium Carbonate, Salt, Reduced Iron", C7),
    "oats": src("https://www.heb.com/product-detail/h-e-b-old-fashioned-oats-42-oz/1527031", "retailer_listing",
                HEB + "H-E-B Old Fashioned Oats 42 oz $3.99 ($0.10/oz); serving 1/2 cup (40g), about 30 servings", C7),
    "minute": src("https://www.heb.com/product-detail/minute-instant-white-rice-14-oz/1088685", "retailer_listing",
                  HEB + "Minute Instant White Rice 14 oz $2.74 ($0.20/oz); ingredients Precooked Long Grain Rice", C7),
    "rice": src("https://www.heb.com/product-detail/h-e-b-enriched-long-grain-white-rice-2-lbs/127178", "retailer_listing",
                HEB + "H-E-B Enriched Long Grain White Rice 2 lbs $1.82 ($0.06/oz)", C7),
    "petite": src("https://www.heb.com/product-detail/h-e-b-fresh-sweet-petite-baby-carrots-12-oz/4833592", "retailer_listing",
                  HEB + "H-E-B Fresh Sweet Petite Baby Carrots 12 oz $2.04 ($0.17/oz)", C7),
    "baby": src("https://www.heb.com/product-detail/h-e-b-fresh-baby-carrots-1-lb/4833574", "retailer_listing",
                HEB + "H-E-B Fresh Baby Carrots 1 lb $0.89 ($0.06/oz); serving 1/2 cup (85g), about 5 servings", C7),
    "shred": src("https://www.heb.com/product-detail/h-e-b-mild-cheddar-shredded-cheese-8-oz/127182", "retailer_listing",
                 HEB + "H-E-B Mild Cheddar Shredded Cheese 8 oz $2.98 ($0.37/oz); serving 1/4 cup (28g), about 8 servings", C7),
    "block": src("https://www.heb.com/product-detail/h-e-b-mild-cheddar-cheese-8-oz/127743", "retailer_listing",
                 HEB + "H-E-B Mild Cheddar Cheese (block) 8 oz $2.98 ($0.37/oz)", C7),
    "eggs": src("https://www.heb.com/product-detail/h-e-b-grade-aa-cage-free-large-white-eggs-12-ct/325137", "retailer_listing",
                HEB + "H-E-B Grade AA Cage Free Large White Eggs 12 ct $2.86 ($0.24/ct)", C7),
    "bread": src("https://www.heb.com/product-detail/h-e-b-round-top-large-white-enriched-sliced-bread-20-oz/395830",
                 "retailer_listing", HEB + "H-E-B Round Top Large White Enriched Sliced Bread 20 oz $2.48; serving 1 slice, "
                 "about 24 servings", C7),
    "yog": src("https://www.heb.com/product-detail/h-e-b-17g-protein-nonfat-greek-yogurt-plain-32-oz/1715428",
               "retailer_listing", HEB + "H-E-B 17g Protein Nonfat Greek Yogurt Plain 32 oz $4.88; serving 3/4 cup (170g), "
               "about 5 servings", C7),
    "blue": src("https://www.heb.com/product-detail/h-e-b-frozen-blueberries-16-oz/126221", "retailer_listing",
                HEB + "H-E-B Frozen Blueberries 16 oz $2.53; serving 1 cup (140g), about 3 servings", C7),
    "pb": src("https://www.heb.com/product-detail/h-e-b-made-in-texas-creamy-peanut-butter-18-oz/1581938", "retailer_listing",
              HEB + "H-E-B Made in Texas Creamy Peanut Butter 18 oz $2.62; serving 2 Tbsp (32g), about 16 servings", C7),
    "tort": src("https://www.heb.com/product-detail/h-e-b-original-fajita-flour-tortillas-20-ct/324983", "retailer_listing",
                HEB + "H-E-B Original Fajita Flour Tortillas 20 ct $2.12; serving 1 tortilla (34g), 20 servings", C7),
    "cold": src("https://www.foodsafety.gov/food-safety-charts/cold-food-storage-charts", "standard",
                "FoodSafety.gov cold food storage chart (fridge 40 F or below, freezer 0 F or below): raw eggs in shell "
                "3 to 5 weeks, do not freeze in shell; ground meat 1 to 2 days / 3 to 4 months; chicken pieces 1 to 2 days / "
                "9 months; bacon 1 week / 1 month; luncheon meat opened 3 to 5 days, unopened 2 weeks, freezer 1 to 2 months; "
                "freezer guidelines are for quality only, food kept at 0 F can be kept indefinitely", C7),
}
SRC_HEB = "Prices: heb.com, SoCo H-E-B, Dec 5, 2026"

post(id="v17-swaps-heb", day=9, slot="B", format="carousel", series="better_swaps",
     topic="If you buy these, try these: three cheaper swaps at H-E-B SoCo, price and unit price",
     hooks=[H("number", "If you buy these, try these instead", "If you buy these, try these"),
            H("question", "Paying for convenience at H-E-B?"),
            H("local", "3 swaps at H-E-B SoCo, priced")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "gen_photo", "photo": "oats-rice-carrots-spread", "sub": "3 swaps, priced at H-E-B SoCo"},
         {"type": "gen_photo", "photo": "oatmeal-bowl", "title": "oats", "total": "$0.10/oz",
          "items": [{"kicker": "IF YOU BUY", "hl": False, "name": "Quaker Instant Oatmeal, 10 packets", "cost": "$2.97",
                     "detail": "$0.30 per oz"},
                    {"kicker": "TRY", "hl": True, "name": "H-E-B Old Fashioned Oats, 42 oz", "cost": "$3.99",
                     "detail": "$0.10 per oz"}],
          "source": "Instant label: whole grain oats, calcium carbonate, salt, reduced iron. " + SRC_HEB},
         {"type": "gen_photo", "photo": "white-rice-bowl", "title": "white rice", "total": "$0.06/oz",
          "items": [{"kicker": "IF YOU BUY", "hl": False, "name": "Minute Instant White Rice, 14 oz", "cost": "$2.74",
                     "detail": "$0.20 per oz"},
                    {"kicker": "TRY", "hl": True, "name": "H-E-B Long Grain White Rice, 2 lb", "cost": "$1.82",
                     "detail": "$0.06 per oz"}],
          "source": "Minute's label: precooked long grain rice. Per ounce, dry. " + SRC_HEB},
         {"type": "gen_photo", "photo": "baby-carrots-bowl", "title": "baby carrots", "total": "$0.06/oz",
          "items": [{"kicker": "IF YOU BUY", "hl": False, "name": "H-E-B Sweet Petite Baby Carrots, 12 oz", "cost": "$2.04",
                     "detail": "$0.17 per oz"},
                    {"kicker": "TRY", "hl": True, "name": "H-E-B Fresh Baby Carrots, 1 lb", "cost": "$0.89",
                     "detail": "$0.06 per oz"}],
          "source": SRC_HEB},
         {"type": "text", "title": "Not every swap saves",
          "body": "H-E-B mild cheddar costs $0.37 per oz shredded and $0.37 per oz as a block (8 oz each). "
                  "Check the unit price before you switch.",
          "source": SRC_HEB},
         {"type": "cta", "title": "Want the full price list?", "body": KEYWORD_CTA}],
     caption=tcap("Three swaps at H-E-B SoCo, checked on heb.com Dec 5.", "swaps",
                  [("Oatmeal", "Quaker Instant Original is $0.30/oz (10 packets × 28 g); H-E-B Old Fashioned Oats "
                                "is $0.10/oz."),
                   ("Rice", "Minute Instant White Rice is $0.20/oz; H-E-B Long Grain White Rice is $0.06/oz."),
                   ("Carrots", "H-E-B Sweet Petite Baby Carrots are $0.17/oz; regular H-E-B baby carrots are $0.06/oz.")],
                  "One that doesn't save: H-E-B shredded and block mild cheddar are both $0.37/oz. "
                  "Prices may vary in store."),
     cta=KEYWORD_CTA,
     first_comment="Sources: heb.com product pages at SoCo H-E-B, Dec 5, 2026. Quaker per-oz price = $2.97 / (10 × 28 g). "
                   "Prices change; check the shelf tag.",
     claims=[claim("p_oat", "Oatmeal prices", "price", S10["quaker"], S10["oats"]),
             claim("p_rice", "Rice prices", "price", S10["minute"], S10["rice"]),
             claim("p_car", "Carrot prices", "price", S10["petite"], S10["baby"]),
             claim("p_ched", "Cheddar shredded vs block", "price", S10["shred"], S10["block"])])

PL = "Per-plate cost = price ÷ servings on the label. " + SRC_HEB
post(id="v18-plates-under-2", day=7, slot="B", format="carousel", series="smart_tip",
     topic="Three 3-ingredient plates under $2 each, priced at H-E-B SoCo",
     hooks=[H("number", "3 plates under $2 at H-E-B", "3 plates under $2 at H-E-B"),
            H("question", "What does a $1 plate look like at H-E-B?"),
            H("local", "Three H-E-B plates, priced per plate")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "photo_title", "title": "", "sub": "3 ingredients each, priced at H-E-B SoCo", "photo_query": "breakfast plate"},
         {"type": "plate", "title": "Breakfast tacos",
          "items": [{"short": "Tortillas", "name": "2 H-E-B fajita flour tortillas", "cost": "$0.21"},
                    {"short": "Eggs", "name": "2 H-E-B cage-free large eggs", "cost": "$0.48"},
                    {"short": "Cheddar", "name": "1/4 cup H-E-B shredded cheddar", "cost": "$0.37"}],
          "total": "$1.06", "source": PL},
         {"type": "plate", "title": "Yogurt bowl",
          "items": [{"short": "Yogurt", "name": "3/4 cup H-E-B plain Greek yogurt", "cost": "$0.98"},
                    {"short": "Blueberries", "name": "1 cup H-E-B frozen blueberries", "cost": "$0.84"},
                    {"short": "Peanut butter", "name": "2 Tbsp H-E-B creamy peanut butter", "cost": "$0.16"}],
          "total": "$1.98", "source": PL},
         {"type": "plate", "title": "PB toast + carrots",
          "items": [{"short": "Bread", "name": "2 slices H-E-B Round Top white bread", "cost": "$0.21"},
                    {"short": "Peanut butter", "name": "2 Tbsp H-E-B creamy peanut butter", "cost": "$0.16"},
                    {"short": "Carrots", "name": "1/2 cup H-E-B baby carrots", "cost": "$0.18"}],
          "total": "$0.55", "source": PL},
         {"type": "text", "title": "How we priced it",
          "body": "Each item's heb.com price divided by the servings on its label. Labels say \"about\" for most, "
                  "so treat these as close, not exact. You still buy the whole package up front.",
          "source": SRC_HEB},
         {"type": "cta", "title": "Want the full price list?", "body": KEYWORD_CTA}],
     caption=tcap("Three plates, three ingredients each, all under $2 a plate at H-E-B SoCo.", "plates",
                  [("Breakfast tacos", "2 fajita flour tortillas, 2 eggs, 1/4 cup shredded cheddar: about $1.06."),
                   ("Yogurt bowl", "3/4 cup plain Greek yogurt, 1 cup frozen blueberries, 2 Tbsp peanut butter: about "
                                   "$1.98."),
                   ("PB toast + carrots", "2 slices white bread, 2 Tbsp peanut butter, 1/2 cup baby carrots: about $0.55.")],
                  "Per-plate cost = package price ÷ servings on the label, so you still pay for the whole package "
                  "up front."),
     cta=KEYWORD_CTA,
     first_comment="Sources: heb.com product pages at SoCo H-E-B, Dec 5, 2026 (prices and label servings). "
                   "Prices change; check the shelf tag.",
     claims=[claim("p_tacos", "Taco plate costs", "price", S10["tort"], S10["eggs"], S10["shred"]),
             claim("p_bowl", "Yogurt bowl costs", "price", S10["yog"], S10["blue"], S10["pb"]),
             claim("p_toast", "Toast plate costs", "price", S10["bread"], S10["pb"], S10["baby"])])

post(id="v19-wtf-terms", day=24, slot="B", format="carousel", series="better_swaps",
     topic="wtf is it: five confusing grocery label terms, one per slide, with the federal definition",
     hooks=[H("question", "wtf do these labels mean?", "wtf do these labels mean?"),
            H("number", "5 grocery labels, decoded"),
            H("myth", "Most label words don't mean what you think")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "photo_title", "style": "wtf", "title": "", "sub": "5 labels, decoded", "photo_query": "grocery aisle"},
         {"type": "photo_title", "style": "wtf", "title": "wtf is sell-by?", "photo_query": "milk carton",
          "sub": "A date for the store's display, not a safety date.", "source": "USDA FSIS, Food Product Dating"},
         {"type": "photo_title", "style": "wtf", "title": "wtf is pasture-raised?", "photo_query": "hens farm",
          "sub": "No federal rule sets how much pasture. Look for a certifier.",
          "source": "FSIS notice, Sept 10, 2024"},
         {"type": "photo_title", "style": "wtf", "title": "wtf is \"natural\"?", "photo_query": "raw meat",
          "sub": "On meat and poultry: no artificial ingredients or added color, minimally processed.",
          "source": "USDA FSIS labeling terms"},
         {"type": "photo_title", "style": "wtf", "title": "wtf is unit price?", "photo_query": "supermarket shelf",
          "sub": "Price per ounce or pound, so you can compare sizes and brands.",
          "source": "NIST Handbook 130 (2026)"},
         {"type": "photo_title", "style": "wtf", "title": "wtf is Product of USA?", "photo_query": "beef",
          "sub": "On meat, poultry and eggs: born, raised, slaughtered and processed in the US.",
          "source": "FSIS final rule, in force Jan 1, 2026"},
         {"type": "cta", "title": "Which label should we decode next?", "body": KEYWORD_CTA}],
     caption=tcap("Five label words people pay extra for, and what they mean.", "labels",
                  [("Sell-by", "tells the store how long to display the product; it isn't a safety date (FSIS)."),
                   ("Pasture-raised", "no federal rule sets how much pasture; a third-party certifier sets one (FSIS, 2024)."),
                   ("Natural", "on meat and poultry, no artificial ingredients or added color and minimally processed (FSIS)."),
                   ("Unit price", "the price per ounce or pound, for comparing sizes and brands (NIST Handbook 130)."),
                   ("Product of USA", "on meat, poultry and eggs, born, raised, slaughtered and processed in the US since "
                                      "Jan 1, 2026 (FSIS).")],
                  "Photos are stock photos."),
     cta=KEYWORD_CTA,
     first_comment="Sources: FSIS Food Product Dating; FSIS Federal Register notice Sept 10, 2024; FSIS meat and poultry "
                   "labeling terms; NIST Handbook 130 (2026) unit pricing; FSIS final rule Mar 18, 2024.",
     claims=[claim("sellby", "Sell-by is not a safety date", "definition", S3["dating"]),
             claim("pasture", "No federal pasture-raised standard", "definition", S["fr_2024"]),
             claim("natural", "FSIS natural definition", "definition", S["fsis_terms"]),
             claim("unit", "Unit price definition", "definition", S["nist"]),
             claim("pusa", "Product of USA rule", "definition", S3["pusa"])])

ST = "FoodSafety.gov cold food storage chart"
post(id="e07-store-it-right", evergreen=True, priority=2, format="carousel", series="evergreen",
     topic="Store it right, waste less: fridge and freezer times for five foods",
     hooks=[H("number", "Store it right, waste less", "Store it right, waste less"),
            H("question", "How long does it really last in the fridge?"),
            H("warning", "Stop tossing food you could have frozen")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "photo_title", "title": "", "sub": "Fridge vs freezer, five foods", "photo_query": "refrigerator food"},
         {"type": "store", "title": "Raw eggs in the shell", "fridge": "3 to 5 weeks", "freezer": "Don't freeze in shell",
          "tip": "To freeze, beat yolks and whites together first.", "source": ST},
         {"type": "store", "title": "Ground beef or turkey", "fridge": "1 to 2 days", "freezer": "3 to 4 months",
          "tip": "Not cooking it in 2 days? Freeze it the day you buy it.", "source": ST},
         {"type": "store", "title": "Chicken pieces", "fridge": "1 to 2 days", "freezer": "9 months", "source": ST},
         {"type": "store", "title": "Bacon", "fridge": "1 week", "freezer": "1 month", "source": ST},
         {"type": "store", "title": "Lunch meat", "fridge": "3 to 5 days once opened", "freezer": "1 to 2 months",
          "tip": "Unopened: 2 weeks in the fridge.", "source": ST},
         {"type": "text", "title": "Freezer times are for quality",
          "body": "Food kept frozen at 0°F stays safe indefinitely. The freezer times above are for best quality.",
          "source": ST},
         {"type": "cta", "title": "Which food should we do next?", "body": KEYWORD_CTA}],
     caption=tcap("Fridge vs freezer for five foods people toss the most. Fridge at 40°F or below, freezer at 0°F.",
                  "storage times",
                  [("Raw eggs", "3 to 5 weeks in the fridge; don't freeze them in the shell."),
                   ("Ground meat", "1 to 2 days in the fridge, 3 to 4 months frozen."),
                   ("Chicken pieces", "1 to 2 days in the fridge, 9 months frozen."),
                   ("Bacon", "1 week in the fridge, 1 month frozen."),
                   ("Lunch meat", "3 to 5 days once opened, 2 weeks unopened, 1 to 2 months frozen.")],
                  "Freezer times are for quality; food kept at 0°F stays safe indefinitely."),
     cta=KEYWORD_CTA,
     first_comment="Source: FoodSafety.gov Cold Food Storage Chart, checked Dec 5, 2026.",
     claims=[claim("store", "Fridge and freezer times", "definition", S10["cold"])])


# =========================================================== WEEKLY RUN DEC 6: HOLIDAY TREND PICKS + TIKTOK FOOD SAFETY
# Sources fetched Dec 6, 2026. No H-E-B prices this run (the device browser wasn't reachable), so these posts use
# published survey and federal numbers, labelled with their source and date.
C11 = "2026-12-06"
S11 = {
    "afbf": src("https://www.fb.org/news-release/cost-of-thanksgiving-dinner-increases-remains-below-2022-record-high",
                "survey", "AFBF news release Nov 18, 2026: classic Thanksgiving dinner for 10 costs $58.63, about $5.86 per "
                "person, more than 6% up from 2025, $5.42 below the 2022 record $64.05. South $54.33, Midwest $56.89, West "
                "$58.74, Northeast $61.57. 16-lb turkey $23.68 ($1.48/lb, up 10.1%). Pumpkin pie mix 30 oz $4.24, milk gal "
                "$4.05, veggie tray $1.31, misc $3.84, rolls $3.81, pie crusts $3.28, peas 1 lb $1.99, cranberries 12 oz "
                "$2.48, whipping cream $1.84, sweet potatoes 3 lb $4.20, stuffing 14 oz $3.91. Volunteer shoppers checked "
                "prices the first week of November.", C11),
    "ers": src("https://ers.usda.gov/data-products/food-price-outlook/summary-findings", "government_data",
               "USDA ERS Food Price Outlook, updated 11/24/2026: 2026 all food +2.9%, food at home +2.4%, food away from "
               "home +3.6%. Food at home in October 2026 was 2.2% higher than September 2025 (October 2025 CPI missing, "
               "shutdown). Eggs forecast -29.5% in 2026; beef and veal +9.0%.", C11),
    "turkey": src("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/poultry/happy-thanksgiving",
                  "standard", "USDA FSIS: thaw in the fridge about 24 hours per 4 to 5 lb; after thawing safe in the fridge 1 "
                  "to 2 days. Cold water: 30 minutes per pound, in original wrapping, change water every 30 minutes, cook "
                  "immediately. Counter or hot-water thawing is not safe. Cook to 165°F; check thickest part of the breast, "
                  "innermost wing and innermost thigh, not touching bone. Leftovers up to four days in the fridge, freezer 2 "
                  "to 6 months for best quality; reheat to 165°F. Don't leave perishables out more than two hours (one hour "
                  "above 90°F). USDA does not recommend stuffing a whole turkey; stuffing center must reach 165°F; don't stuff "
                  "the night before. Safest not to wash raw turkey; bacteria can spread around the kitchen.", C11),
}
SRC_AFBF = "AFBF Thanksgiving dinner survey, Nov 18, 2026 (national)"
SRC_FSIS = "Source: USDA FSIS holiday turkey food safety page, checked Dec 6, 2026."

post(id="v20-guess-dinner-cost", retired=True, day=10, slot="A", format="reel", series="smart_tip",
     topic="Guess the price: holiday dinner for 10 (AFBF survey)",
     hooks=[H("question", "Okay, guess what a turkey dinner for ten cost this year.", "Guess what dinner for 10 cost"),
            H("number", "$5.86 a person for the whole turkey dinner.", "$5.86 a person"),
            H("local", "Texas is in the cheapest region for turkey dinner.", "The cheapest region for turkey dinner")],
     chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Farm Bureau's holiday dinner survey"},
         {"visual": "fact", "kicker": "Guess", "screen": "$45? $60? $75?",
          "say": "Turkey, stuffing, rolls, sweet potatoes, cranberries, pie. Ten people. Lock in your guess."},
         {"visual": "fact", "kicker": "The answer", "screen": "$58.63 for 10 people",
          "say": "Farm Bureau says... fifty-eight sixty-three. That's like five eighty-six a person."},
         {"visual": "bars", "screen": "Same dinner by region",
          "data": [{"label": "South", "value": 54.33, "hi": True}, {"label": "Midwest", "value": 56.89},
                   {"label": "West", "value": 58.74}, {"label": "Northeast", "value": 61.57}],
          "source": SRC_AFBF,
          "say": "And the South, so us, was the cheapest region. Fifty-four thirty-three."},
         {"visual": "fact", "kicker": "Biggest line", "screen": "16-lb turkey: $23.68",
          "say": "The turkey's the big one. Sixteen pounds, twenty-three sixty-eight. Up about ten percent."},
         {"visual": "cta", "screen": "Comment your guess before the answer", "sub": FOLLOW,
          "say": "Be honest, what did you guess?"}],
     caption="Farm Bureau's classic holiday dinner for 10: $58.63, about $5.86 a person, up more than 6% from 2025. "
             "South $54.33, Midwest $56.89, West $58.74, Northeast $61.57. 16-lb turkey $23.68.\n\n"
             "National volunteer survey from the first week of November, not Austin shelf prices.",
     cta="Comment what you guessed.",
     first_comment="Source: American Farm Bureau Federation news release, Nov 18, 2026. Checked Dec 6, 2026.",
     claims=[claim("afbf", "AFBF dinner for 10 $58.63, regions, turkey $23.68", "statistic", S11["afbf"])])

post(id="v21-dinner-receipt", day=11, slot="A", format="reel", series="smart_tip",
     topic="The holiday dinner receipt, line by line (AFBF survey)",
     hooks=[H("number", "I went through the whole holiday dinner receipt, line by line.", "The $58.63 dinner receipt"),
            H("question", "Which item on the holiday dinner receipt costs the most after turkey?", "What costs most after turkey?"),
            H("myth", "Cranberries aren't the cheap part of the dinner anymore.", "Cranberries went up 8.8%")],
     chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Dinner for 10, Farm Bureau survey"},
         {"visual": "bars", "screen": "The sides",
          "data": [{"label": "Pumpkin pie mix", "value": 4.24}, {"label": "Sweet potatoes 3 lb", "value": 4.20},
                   {"label": "Milk, 1 gal", "value": 4.05}, {"label": "Stuffing mix", "value": 3.91},
                   {"label": "Dinner rolls", "value": 3.81}],
          "source": SRC_AFBF,
          "say": "After the turkey? Pumpkin pie mix and sweet potatoes. Both a little over four bucks."},
         {"visual": "bars", "screen": "The small stuff",
          "data": [{"label": "Pie crusts", "value": 3.28}, {"label": "Cranberries", "value": 2.48, "hi": True},
                   {"label": "Frozen peas", "value": 1.99}, {"label": "Whipping cream", "value": 1.84},
                   {"label": "Veggie tray", "value": 1.31}],
          "source": SRC_AFBF,
          "say": "Cranberries jumped almost nine percent. But pie crusts, peas, whipping cream... actually went down."},
         {"visual": "fact", "kicker": "Add a ham", "screen": "$81.72 with ham, potatoes, green beans",
          "say": "Now add a ham, potatoes and green beans, and you're at eighty-one seventy-two."},
         {"visual": "cta", "screen": "Comment: should we price this in Austin?", "sub": FOLLOW,
          "say": "Want me to price this exact list at Austin stores? Comment yes."}],
     caption="Farm Bureau's holiday dinner for 10, line by line: 16-lb turkey $23.68, pumpkin pie mix $4.24, sweet "
             "potatoes $4.20, milk $4.05, stuffing $3.91, rolls $3.81, misc $3.84, pie crusts $3.28, cranberries $2.48, "
             "peas $1.99, whipping cream $1.84, veggie tray $1.31. Total $58.63.\n\nNational survey, first week of November.",
     cta="Comment yes if we should price this list in Austin.",
     first_comment="Source: American Farm Bureau Federation news release, Nov 18, 2026. Checked Dec 6, 2026.",
     claims=[claim("afbf_items", "AFBF item prices and $81.72 expanded menu", "statistic", S11["afbf"])])

S11["afbf"]["evidence"] += " Expanded menu with boneless ham, russet potatoes and frozen green beans: $81.72."

post(id="v22-thaw-turkey-math", day=14, slot="A", format="reel", series="smart_tip",
     topic="How long to thaw a turkey in the fridge (USDA)",
     hooks=[H("number", "A 16-pound turkey needs about 4 days in the fridge to thaw.", "16 lb turkey = about 4 days"),
            H("warning", "Thawing the turkey on the counter isn't safe.", "Don't thaw it on the counter"),
            H("question", "When do you move the turkey to the fridge?", "When does the turkey go in the fridge?")],
     chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "USDA's thawing math"},
         {"visual": "fact", "kicker": "The rule", "screen": "24 hours per 4 to 5 lb",
          "say": "USDA says to allow about twenty-four hours in the fridge for every four to five pounds."},
         {"visual": "fact", "kicker": "16 lb turkey", "screen": "About 3 to 4 days",
          "say": "So a sixteen-pound turkey needs roughly three to four days. Move it to the fridge early."},
         {"visual": "fact", "kicker": "After it thaws", "screen": "Good for 1 to 2 more days",
          "say": "Once it's thawed, it keeps in the fridge one to two more days."},
         {"visual": "fact", "kicker": "Not safe", "screen": "Counter or hot water",
          "say": "Thawing on the counter or in hot water isn't safe, says USDA."},
         {"visual": "cta", "screen": "Send this to whoever's cooking", "sub": FOLLOW,
          "say": "Send this to whoever's cooking this year."}],
     caption="USDA: thaw a turkey in the fridge about 24 hours per 4 to 5 pounds. A 16-lb bird needs about 3 to 4 days. "
             "Once thawed it keeps 1 to 2 days. Counter and hot-water thawing aren't safe.",
     cta="Send this to whoever's cooking.",
     first_comment=SRC_FSIS,
     claims=[claim("thaw", "Fridge thaw 24 h per 4-5 lb, 1-2 days after, counter unsafe", "definition", S11["turkey"])])

post(id="v23-grocery-wrapped", day=16, slot="B", format="carousel", series="smart_tip",
     topic="Grocery prices in 2026, wrapped (USDA ERS and AFBF)",
     hooks=[H("number", "Your 2026 grocery bill, wrapped"),
            H("question", "Did groceries get cheaper in 2026? Some did."),
            H("myth", "Eggs got cheaper this year. Beef didn't.")],
     chosen_hook=0,
     slideshow=False,
     slides=[
         ex("Your 2026 grocery bill, wrapped", "grocery cart", big=True),
         ex("Eggs: forecast to fall 29.5% in 2026.", "eggs carton", "Biggest drop", "USDA ERS Food Price Outlook, Nov 24, 2026"),
         ex("Beef and veal: forecast to rise 9.0% in 2026.", "beef steak", "Biggest jump", "USDA ERS Food Price Outlook, Nov 24, 2026"),
         ex("Groceries overall: forecast up 2.4% for 2026. Eating out: up 3.6%.", "grocery store aisle", "The whole cart",
            "USDA ERS Food Price Outlook, Nov 24, 2026"),
         ex("October groceries cost 2.2% more than in September 2025.", "shopping basket", "Latest month",
            "USDA ERS (October 2025 CPI is missing because of the shutdown)"),
         ex("Holiday dinner for 10: $58.63 nationally, $54.33 in the South.", "thanksgiving dinner", "Dinner for 10",
            SRC_AFBF),
         ex("What should we track for Austin in 2027? Comment it.", "farmers market", "Your turn"),
     ],
     caption="Grocery prices in 2026, from USDA's November Food Price Outlook: eggs forecast -29.5%, beef and veal +9.0%, "
             "groceries overall +2.4%, eating out +3.6%. October groceries were 2.2% above September 2025. Farm Bureau's "
             "dinner for 10: $58.63, South $54.33.\n\nNational numbers. Comment what we should track in Austin next year.",
     cta="Comment what we should track in 2027.",
     first_comment="Sources: USDA ERS Food Price Outlook summary findings, updated Nov 24, 2026; AFBF news release, "
                   "Nov 18, 2026. Checked Dec 6, 2026.",
     claims=[claim("ers", "ERS 2026 forecasts and October change", "statistic", S11["ers"]),
             claim("afbf", "AFBF dinner $58.63, South $54.33", "statistic", S11["afbf"])])


def safety_c(pid, day, topic, hooks, beats, caption, claim_text, cta="Follow for more grocery tips."):
    post(id=pid, day=day, slot="C", format="reel", series="smart_tip", topic=topic, hashtags=TT_TAGS,
         hooks=[H(*h) for h in hooks],
         beats=[{"visual": "title", "say": "", "screen": "", "sub": topic}]
               + [{"visual": "fact", "kicker": k, "screen": sc, "say": sa} for k, sc, sa in beats]
               + [{"visual": "cta", "screen": "Send this to whoever's cooking", "sub": FOLLOW,
                   "say": "Send this to whoever's cooking."}],
         caption=caption, cta=cta, first_comment=SRC_FSIS,
         claims=[claim("fsis", claim_text, "definition", S11["turkey"])])


safety_c("c10-dont-wash-turkey", 10, "Should you rinse a raw turkey?",
         [("myth", "Rinsing the turkey doesn't make it cleaner.", "Rinsing doesn't make it cleaner"),
          ("question", "Do you rinse the turkey before it goes in?", "Do you rinse the turkey?"),
          ("warning", "Stop rinsing raw turkey in the sink.", "Stop rinsing raw turkey")],
         [("USDA says", "Safest not to wash it", "USDA says it's safest not to wash raw turkey."),
          ("Why", "Bacteria splash around the kitchen", "Washing it can spread bacteria around your sink and counters."),
          ("Instead", "Cook it to 165°F", "Cooking it to one sixty-five is what makes it safe.")],
         "USDA FSIS: it's safest not to wash raw turkey. Rinsing can spread bacteria around the kitchen. Cooking to "
         "165°F is what makes it safe.", "Safest not to wash raw turkey; cook to 165F")
safety_c("c11-cold-water-thaw", 11, "Forgot to thaw the turkey? The cold water method",
         [("question", "Forgot to thaw the turkey? Here's the fast way.", "Forgot to thaw the turkey?"),
          ("number", "30 minutes per pound. That's the cold-water thaw.", "30 minutes per pound"),
          ("warning", "Don't use hot water to thaw a turkey.", "Don't use hot water")],
         [("Keep it wrapped", "Cold water, original wrapping", "Keep the turkey in its wrapping and sink it in cold water."),
          ("Timing", "30 minutes per pound", "Allow about thirty minutes per pound."),
          ("Change it", "New cold water every 30 minutes", "Swap in fresh cold water every thirty minutes."),
          ("Then", "Cook it right away", "Once it's thawed this way, cook it right away.")],
         "USDA FSIS cold-water thaw: keep the turkey wrapped, allow 30 minutes per pound, change the water every 30 "
         "minutes, and cook it right after. Hot water and the counter aren't safe.", "Cold water thaw rules")
safety_c("c12-two-hour-rule", 12, "How long food can sit out at a holiday party",
         [("number", "Two hours. That's how long the food can sit out.", "2 hours on the table"),
          ("question", "How long has that dip been sitting out?", "How long has it been out?"),
          ("warning", "Outside in the heat? The clock is one hour.", "Hot day? 1 hour")],
         [("USDA rule", "2 hours at room temperature", "USDA says don't leave perishable food out more than two hours."),
          ("Hot weather", "1 hour above 90°F", "Above ninety degrees, it's one hour."),
          ("Then", "Fridge it or toss it", "After that, get it in the fridge or toss it.")],
         "USDA FSIS: don't leave perishable food at room temperature more than 2 hours, or 1 hour above 90°F.",
         "2-hour rule, 1 hour above 90F")
safety_c("c13-leftovers-four-days", 13, "How long holiday leftovers last",
         [("number", "Turkey leftovers: four days in the fridge.", "Leftovers: 4 days"),
          ("question", "How many days are leftovers good for?", "How long are leftovers good?"),
          ("myth", "A week in the fridge is too long for leftovers.", "A week is too long")],
         [("Fridge", "Up to 4 days", "USDA says cooked leftovers are good in the fridge up to four days."),
          ("Freezer", "2 to 6 months for best quality", "Frozen, they keep their best quality two to six months."),
          ("Reheat", "To 165°F", "Reheat leftovers to one sixty-five.")],
         "USDA FSIS: leftovers keep up to 4 days in the fridge, 2 to 6 months frozen for best quality. Reheat to 165°F.",
         "Leftovers 4 days fridge, 2-6 months freezer quality, reheat 165F")
safety_c("c14-thermometer-spots", 14, "Where to put the thermometer in a turkey",
         [("number", "Three spots to check the turkey with a thermometer.", "3 thermometer spots"),
          ("question", "Where do you stick the thermometer?", "Where does the thermometer go?"),
          ("myth", "The pop-up timer isn't the only check you need.", "Check 3 spots")],
         [("Target", "165°F", "USDA's safe temperature for turkey is one sixty-five."),
          ("Spot 1", "Thickest part of the breast", "Check the thickest part of the breast."),
          ("Spot 2 and 3", "Innermost wing and thigh", "Then the innermost part of the wing and the thigh."),
          ("Tip", "Don't touch the bone", "Keep the thermometer off the bone.")],
         "USDA FSIS: cook turkey to 165°F. Check the thickest part of the breast, the innermost wing and the innermost "
         "thigh, without touching bone.", "165F and three thermometer spots")
safety_c("c15-stuffing-inside", 15, "Stuffing inside the turkey: what USDA says",
         [("myth", "USDA doesn't recommend stuffing the turkey.", "USDA says don't stuff it"),
          ("question", "Stuffing inside the bird or in a pan?", "Inside the bird or in a pan?"),
          ("warning", "Never stuff the turkey the night before.", "Not the night before")],
         [("USDA", "Doesn't recommend stuffing the bird", "USDA doesn't recommend stuffing a whole turkey."),
          ("If you do", "Stuffing center hits 165°F", "If you do, the center of the stuffing has to reach one sixty-five."),
          ("Timing", "Stuff right before cooking", "And don't stuff it the night before.")],
         "USDA FSIS doesn't recommend stuffing a whole turkey. If you do, stuff it right before cooking and get the "
         "center of the stuffing to 165°F.", "Stuffing guidance")
safety_c("c16-after-thawing", 16, "How long a thawed turkey keeps",
         [("number", "A thawed turkey keeps 1 to 2 days in the fridge.", "Thawed: 1 to 2 days"),
          ("question", "Thawed it too early? Here's your window.", "Thawed it too early?"),
          ("warning", "Don't buy a fresh turkey a week early.", "Fresh turkey: buy late")],
         [("Fridge thawed", "Keeps 1 to 2 days", "Once a turkey thaws in the fridge, USDA gives it one to two days."),
          ("Fresh turkey", "Buy 1 to 2 days before", "Buying fresh? Get it one or two days before you cook."),
          ("Unless", "The tag gives a date", "Unless the tag gives a date to go by.")],
         "USDA FSIS: a fridge-thawed turkey keeps 1 to 2 days. Buy a fresh turkey 1 or 2 days before cooking unless the "
         "tag says otherwise.", "Thawed turkey 1-2 days; buy fresh 1-2 days ahead")
S11["turkey"]["evidence"] += (" Fresh turkeys should not be purchased until one or two days before the holiday unless "
                              "the tag gives a date.")
post(id="c17-egg-prices-2026", day=17, slot="C", format="reel", series="smart_tip",
     topic="Egg prices in 2026: USDA's forecast", hashtags=TT_TAGS,
     hooks=[H("number", "Eggs are forecast to drop almost 30% this year.", "Eggs: down 29.5%"),
            H("question", "Are eggs cheaper this year? USDA says yes.", "Are eggs cheaper this year?"),
            H("myth", "Not everything at the store went up in 2026.", "Not everything went up")],
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "USDA's 2026 food price forecast"},
         {"visual": "fact", "kicker": "Eggs", "screen": "Down 29.5% in 2026",
          "say": "USDA forecasts egg prices to fall about twenty-nine and a half percent this year."},
         {"visual": "fact", "kicker": "Beef and veal", "screen": "Up 9.0%",
          "say": "Beef and veal go the other way, up nine percent."},
         {"visual": "fact", "kicker": "Whole cart", "screen": "Groceries up 2.4%",
          "say": "Groceries overall are forecast up two point four percent."},
         {"visual": "cta", "screen": "Follow for Austin grocery prices", "sub": FOLLOW,
          "say": "Follow for Austin grocery prices."}],
     caption="USDA ERS November forecast for 2026: eggs -29.5%, beef and veal +9.0%, groceries overall +2.4%. "
             "National forecasts, not Austin shelf prices.",
     cta="Follow for Austin grocery prices.",
     first_comment="Source: USDA ERS Food Price Outlook summary findings, updated Nov 24, 2026. Checked Dec 6, 2026.",
     claims=[claim("ers", "ERS 2026 forecasts", "statistic", S11["ers"])])
safety_c("c18-no-counter-thaw", 18, "Why the counter is the wrong place to thaw meat",
         [("warning", "Thawing the turkey on the counter isn't safe.", "Counter thawing isn't safe"),
          ("question", "Where does your turkey thaw?", "Where does it thaw?"),
          ("myth", "Hot water doesn't thaw it safely either.", "Hot water isn't safe either")],
         [("Not safe", "Counter or hot water", "USDA says thawing on the counter or in hot water isn't safe."),
          ("Safe", "Fridge, cold water or microwave", "Use the fridge, cold water or the microwave."),
          ("Fast ways", "Cook right after", "With cold water or the microwave, cook it right after.")],
         "USDA FSIS: thawing a turkey on the counter or in hot water isn't safe. Use the fridge, cold water or the "
         "microwave, and cook right after the last two.", "Safe and unsafe thawing methods")
S11["turkey"]["evidence"] += " Microwave thawing is OK if cooked immediately."


# =========================================================== NEW FORMATS (John's favorite Reels/posts, Dec 8 2026)
# Weekly rotation: Tuesday A = "tags" price-tag Reel, Thursday A = "just" label Reel, Saturday B = "tiers"
# carousel. Rendered by rg/formats.py; voice rotates through the pool and every video ends on
# "Comment KEYWORD to receive ...". Pin photos with photo_id (Pixabay auto-search picks badly).
D7 = "2026-12-07"


def heb7(q, evidence):
    return src("https://www.heb.com/search?q=" + q, "retailer_listing",
               "H-E-B SoCo (Austin) online listing, logged out, " + D7 + ": " + evidence, D7)


HEB7 = {
    "eggs": heb7("eggs", "Hill Country Fare Grade A Large White Eggs 12 ct $1.67; H-E-B Grade AA Cage Free Large "
                 "Brown 12 ct $2.66; Central Market Pasture Raised Large Brown 12 ct $5.98"),
    "avocado": heb7("avocado", "Fresh Small Hass Avocado $0.56 each; Fresh Large Hass Avocado $1.47 each (sale, "
                    "reg $1.78); H-E-B Organics Hass Avocados 3 ct bag $4.86"),
    "bread": heb7("100%25%20whole%20wheat%20bread", "H-E-B 100% Whole Wheat Sliced Bread 20 oz $2.38 (price cut, "
                  "reg $2.68), about 20 slices of 28 g; Nature's Own 100% Whole Wheat 20 oz $3.76; Dave's Killer "
                  "Bread 100% Whole Wheat Organic 25 oz $6.42"),
    "berries": heb7("strawberries", "Fresh Strawberries 1 lb $4.65; H-E-B Frozen Whole Strawberries 16 oz $2.86; "
                    "H-E-B Fresh Cut Strawberries avg 1.2 lb $5.98 ($4.98/lb)"),
}
FDA_GF = src("https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/questions-and-answers-gluten-free-food-labeling-final-rule",
             "standard", "FDA gluten-free rule Q&A: gluten-containing grains are wheat, rye, barley and their "
             "crossbred hybrids; inherently gluten-free foods (e.g., bottled spring water, fresh fruits and "
             "vegetables, and fresh seafood) may bear a gluten-free claim", D7)
FSIS_HORMONES = src("https://www.fsis.usda.gov/es/node/3311", "standard",
                    "FSIS labeling terms: hormones are not allowed in raising hogs or poultry; 'no hormones added' "
                    "on pork or poultry must be followed by 'Federal regulations prohibit the use of hormones'", D7)

post(id="f01-tags-heb-breakfast", day=13, slot="A", format="reel", style="tags", series="smart_tip",
     series_label="AUSTIN PRICES",
     topic="Price-tag Reel: a real-food breakfast priced item by item at H-E-B SoCo ($2.24)",
     hooks=[H("number", "A real-food breakfast for $2.24 at H-E-B.", "Real-food breakfast: $2.24"),
            H("question", "What does a real-food breakfast cost in Austin?", "What does breakfast cost?"),
            H("local", "Breakfast priced at the South Congress H-E-B.", "Breakfast at SoCo H-E-B")], chosen_hook=0,
     header="Real-food breakfast", subheader="Priced at the SoCo H-E-B",
     items=[
         {"short": "2 eggs", "cost": "$0.28", "name": "Hill Country Fare Grade A Large White Eggs, 12 ct, $1.67",
          "photo_query": "eggs carton", "photo_id": 379406, "say": "Two eggs... twenty-eight cents."},
         {"short": "2 slices toast", "cost": "$0.24",
          "name": "H-E-B 100% Whole Wheat Sliced Bread 20 oz, $2.38 sale (about 20 slices)",
          "photo_query": "toast bread", "photo_id": 6774157, "say": "Two slices of whole wheat toast, twenty-four cents."},
         {"short": "1 small avocado", "cost": "$0.56", "name": "Fresh Small Hass Avocado, $0.56 each",
          "photo_query": "avocado cut", "photo_id": 6999388, "say": "One small avocado, fifty-six cents."},
         {"short": "4 oz strawberries", "cost": "$1.16", "name": "Fresh Strawberries 1 lb, $4.65",
          "photo_query": "strawberries bowl", "photo_id": 3431119,
          "say": "And four ounces of strawberries... a dollar sixteen."}],
     plate_query="breakfast eggs avocado", plate_line="The whole plate", total="$2.24",
     total_sub="per person, at H-E-B prices", question="Cheaper than you guessed?",
     source="Prices: heb.com, SoCo H-E-B, Dec 7, 2026. Cost = price ÷ count, slices or weight.",
     say_intro="I looked up a real-food breakfast at the South Congress H-E-B...",
     say_plate="The whole plate? Two twenty-four. Is that cheaper than you guessed?",
     caption="2 eggs $0.28 + 2 slices whole wheat toast $0.24 + 1 small avocado $0.56 + 4 oz strawberries $1.16 "
             "= $2.24.\n\nPrices from heb.com for the SoCo H-E-B on Dec 7, 2026. Bread was on a price cut "
             "($2.38, about 20 slices).",
     cta="What's your go-to breakfast and what does it cost you?",
     first_comment="Sources: heb.com listings for the South Congress H-E-B, checked Dec 7, 2026. Per-item cost = "
                   "package price ÷ count, slices or ounces.",
     claims=[claim("eggs", "Hill Country Fare Grade A Large White 12 ct is $1.67 at H-E-B SoCo, $0.14 an egg",
                   "price", HEB7["eggs"]),
             claim("bread", "H-E-B 100% Whole Wheat 20 oz is $2.38 on a price cut, about 20 slices, $0.12 a slice",
                   "price", HEB7["bread"]),
             claim("avocado", "Fresh Small Hass Avocado is $0.56 at H-E-B SoCo", "price", HEB7["avocado"]),
             claim("berries", "Fresh Strawberries 1 lb are $4.65 at H-E-B SoCo, $1.16 for 4 oz", "price",
                   HEB7["berries"])])

post(id="f02-just-labels-hormones-gluten", day=15, slot="A", format="reel", style="just", series="label_breakdown",
     cta_keyword="GUIDE",
     topic='Label Reel: "no hormones added" chicken and pork, "gluten-free" water (FSIS, FDA)',
     hooks=[H("myth", '"No hormones added" chicken? That\'s just chicken.', "That's just CHICKEN"),
            H("question", "Paying extra for no hormones on chicken?", "Paying extra for no hormones?"),
            H("number", "Two labels every package already earns.", "2 labels every package earns")], chosen_hook=0,
     beats=[
         {"photo_query": "raw chicken", "photo_id": 7168569, "small": '"No hormones added" chicken?', "big": "CHICKEN",
          "after": "Hormones aren't allowed in any of it.", "source": "USDA FSIS labeling terms", "secs": 3.4,
          "say": 'Okay... "no hormones added" chicken? That\'s just... chicken. Hormones aren\'t allowed in any of it.'},
         {"photo_query": "raw pork chops", "photo_id": 6961797, "small": '"No hormones added" pork?', "big": "PORK",
          "after": "Same rule for every hog.", "source": "USDA FSIS labeling terms", "secs": 3.0,
          "say": "Same deal with pork. No hog in the country gets them either."},
         {"photo_query": "water bottle", "small": '"Gluten-free" water?', "big": "WATER",
          "after": "Gluten comes from wheat, barley and rye.", "source": "FDA gluten-free labeling rule", "secs": 3.0,
          "say": 'And "gluten-free" water? Gluten comes from wheat, barley and rye... water never had any.'},
         {"bg": "field", "small": "Pay for what's in it.", "big": "NOT LABELS", "after": "Which label got you?",
          "wordmark": True, "secs": 3.2, "say": "So pay for what's in it... not labels. Which one got you?"}],
     caption='"No hormones added" on chicken or pork costs you nothing extra to get: federal rules don\'t allow '
             "hormones in raising poultry or hogs, so every package qualifies. USDA makes the label add that line too."
             '\n\nBottled water can say "gluten-free" because gluten comes from wheat, barley and rye. Water never had any.',
     cta="Which label have you paid extra for? Tell us below.",
     first_comment="Sources: USDA FSIS meat and poultry labeling terms (fsis.usda.gov); FDA Q&A on the gluten-free "
                   "labeling rule (fda.gov).",
     claims=[claim("hormones", "Hormones are not allowed in raising hogs or poultry; 'no hormones added' must say "
                   "federal rules prohibit them", "general", FSIS_HORMONES),
             claim("gluten", "Gluten grains are wheat, rye, barley and crossbreeds; naturally gluten-free foods like "
                   "bottled water may carry the claim", "general", FDA_GF)])

post(id="f03-tiers-heb-breakfast", day=17, slot="B", format="carousel", style="tiers", series="smart_tip",
     series_label="AUSTIN PRICES",
     topic="Budget, middle or splurge: eggs, avocados, bread and strawberries at H-E-B SoCo by unit price",
     hooks=[H("number", "Budget, middle or splurge at H-E-B?", "Budget, middle or splurge?"),
            H("question", "Where is the splurge worth it?", "Is the splurge worth it?"),
            H("local", "Four breakfast staples, three prices, one Austin H-E-B.", "3 prices, 1 Austin H-E-B")], chosen_hook=0,
     source="heb.com, SoCo H-E-B, Dec 7, 2026",
     slides=[
         {"type": "photo_title", "title": "Budget, middle or splurge?",
          "sub": "4 breakfast staples at the SoCo H-E-B, by unit price", "photo_query": "grocery shelves",
          "photo_id": 949913},
         {"type": "tiers", "title": "Eggs", "photo_query": "brown eggs carton", "columns": [
             {"photo_id": 379406, "photo_query": "white eggs", "price": "$0.14", "unit": "per egg",
              "name": "Hill Country Fare Grade A Large White, 12 ct, $1.67"},
             {"photo_query": "brown eggs", "price": "$0.22", "unit": "per egg",
              "name": "H-E-B Grade AA Cage Free Large Brown, 12 ct, $2.66"},
             {"photo_query": "brown eggs basket", "price": "$0.50", "unit": "per egg",
              "name": "Central Market Pasture Raised Large Brown, 12 ct, $5.98"}],
          "takeaway": "1 pasture-raised dozen costs the same as 3.6 budget dozens"},
         {"type": "tiers", "title": "Avocados", "photo_query": "avocado", "columns": [
             {"photo_id": 6999388, "photo_query": "avocado", "price": "$0.56", "unit": "each",
              "name": "Fresh Small Hass Avocado"},
             {"photo_id": 5153260, "photo_query": "avocado halves", "price": "$1.47", "unit": "each",
              "name": "Fresh Large Hass Avocado", "note": "Sale, reg. $1.78"},
             {"photo_id": 2454367, "photo_query": "avocados", "price": "$1.62", "unit": "each",
              "name": "H-E-B Organics Hass, 3 ct bag, $4.86"}],
          "takeaway": "Small vs large is the real price gap"},
         {"type": "tiers", "title": "Bread", "photo_query": "sliced bread", "columns": [
             {"photo_id": 2190244, "photo_query": "bread slices", "price": "$0.12", "unit": "per oz",
              "name": "H-E-B 100% Whole Wheat, 20 oz, $2.38", "note": "Price cut, reg. $2.68"},
             {"photo_query": "sliced bread", "price": "$0.19", "unit": "per oz",
              "name": "Nature's Own 100% Whole Wheat, 20 oz, $3.76"},
             {"photo_id": 6774157, "photo_query": "whole wheat bread", "price": "$0.26", "unit": "per oz",
              "name": "Dave's Killer Bread 100% Whole Wheat Organic, 25 oz, $6.42"}],
          "takeaway": "Same 100% whole wheat label, over 2x per oz"},
         {"type": "tiers", "title": "Strawberries", "photo_query": "strawberries", "columns": [
             {"photo_id": 4463296, "photo_query": "frozen strawberries", "price": "$0.18", "unit": "per oz",
              "name": "H-E-B Frozen Whole Strawberries, 16 oz, $2.86"},
             {"photo_id": 3431119, "photo_query": "strawberries", "price": "$0.29", "unit": "per oz",
              "name": "Fresh Strawberries, 1 lb, $4.65"},
             {"photo_id": 6014361, "photo_query": "strawberries bowl", "price": "$0.31", "unit": "per oz",
              "name": "H-E-B Fresh Cut Strawberries, avg. 1.2 lb, $5.98 ($4.98/lb)"}],
          "takeaway": "Frozen costs 38% less per oz than fresh"}],
     caption="Same breakfast staples, three price tiers, all from heb.com for the SoCo H-E-B on Dec 7, 2026. "
             "We rank by unit price only. Pick the tier that fits your week.",
     cta="Which one do you always splurge on?",
     first_comment="Sources: heb.com listings for the South Congress H-E-B, checked Dec 7, 2026. Unit price = "
                   "package price ÷ count or ounces.",
     claims=[claim("eggs", "Egg unit prices $0.14 / $0.22 / $0.50 at H-E-B SoCo", "price", HEB7["eggs"]),
             claim("avocado", "Avocados $0.56 / $1.47 sale / $1.62 each at H-E-B SoCo", "price", HEB7["avocado"]),
             claim("bread", "Bread $0.12 / $0.19 / $0.26 per oz at H-E-B SoCo", "price", HEB7["bread"]),
             claim("berries", "Strawberries $0.18 / $0.29 / $0.31 per oz at H-E-B SoCo", "price", HEB7["berries"])])

post(id="f04-just-labels-turkey-apples-salmon", day=22, slot="A", format="reel", style="just", cta_keyword="GUIDE",
     series="label_breakdown",
     topic='Label Reel: "no hormones added" turkey, "gluten-free" apples and salmon (FSIS, FDA)',
     hooks=[H("myth", '"No hormones added" turkey? That\'s just turkey.', "That's just TURKEY"),
            H("question", "Paying extra for a no-hormone turkey?", "Paying extra for no hormones?"),
            H("number", "Three labels that were always true.", "3 labels that were always true")], chosen_hook=0,
     beats=[
         {"photo_query": "raw turkey meat", "photo_id": 4734514, "small": '"No hormones added" turkey?', "big": "TURKEY",
          "after": "No poultry gets hormones. Any of it.", "source": "USDA FSIS labeling terms", "secs": 3.4,
          "say": 'Holiday turkey says "no hormones added"? That\'s just... turkey. Hormones aren\'t allowed in any poultry.'},
         {"photo_query": "red apples", "photo_id": 8212695, "small": '"Gluten-free" apples?', "big": "APPLES",
          "after": "Gluten comes from wheat, barley and rye.", "source": "FDA gluten-free labeling rule", "secs": 3.0,
          "say": '"Gluten-free" apples? Gluten comes from wheat, barley and rye... fresh fruit never had any.'},
         {"photo_query": "raw salmon fillet", "photo_id": 2326479, "small": '"Gluten-free" salmon?', "big": "SALMON",
          "after": "Fresh seafood never had any either.", "source": "FDA gluten-free labeling rule", "secs": 3.0,
          "say": "Same with fresh salmon. The sticker is true... it was always true."},
         {"bg": "field", "small": "Pay for what's in it.", "big": "NOT LABELS", "after": "Seen one this week?",
          "wordmark": True, "secs": 3.2, "say": "So pay for what's in it... not labels. Seen one this week?"}],
     caption='"No hormones added" on a turkey is true of every turkey: federal rules don\'t allow hormones in '
             "raising poultry, and USDA makes the label say so.\n\n"
             '"Gluten-free" on fresh apples or fresh salmon is true too. Gluten comes from wheat, barley and rye, '
             "and FDA lists fresh fruits, vegetables and seafood as foods that are gluten-free by nature.",
     cta="Which label have you seen on something that never had it?",
     first_comment="Sources: USDA FSIS meat and poultry labeling terms (fsis.usda.gov); FDA Q&A on the gluten-free "
                   "labeling rule (fda.gov).",
     claims=[claim("hormones", "Hormones are not allowed in raising poultry; 'no hormones added' on poultry must say "
                   "federal rules prohibit them", "general", FSIS_HORMONES),
             claim("gluten", "Gluten grains are wheat, rye, barley; fresh fruits, vegetables and fresh seafood are "
                   "inherently gluten-free and may carry the claim", "general", FDA_GF)])


# =========================================================== PRICE-SURPRISE REELS (Dec 9, 2026)
# Dec 8 numbers: real Austin price comparisons with a surprise win; plain definition and guess-the-price Reels
# lose people in 2-3 s. These replace the queued definition / guess Reels for Dec 10, 11, 12 and 14
# (docs/format-rotation.md). Prices: the weekly basket check of Dec 8 (site/basket/basket.json), each read
# on the store's own site with the Austin store selected.
D8 = "2026-12-08"


def shelf(url, store, evidence):
    return src(url, "retailer_listing", store + " online listing, Austin store selected, " + D8 + ": " + evidence, D8)


BASKET8 = {
    "chicken_walmart": shelf("https://www.walmart.com/ip/Freshness-Guaranteed-Boneless-Skinless-Chicken-Breasts-2-75-7-0-lb-Tray/27935840",
                             "Walmart E Ben White Supercenter", "Freshness Guaranteed Boneless Skinless Chicken Breasts, tray, "
                             "$2.23/lb (Rollback)"),
    "chicken_heb": shelf("https://www.heb.com/product-detail/h-e-b-natural-boneless-chicken-breasts-avg-1-39-lbs/2231854",
                         "H-E-B SoCo", "H-E-B Natural Boneless Chicken Breasts, Avg. 1.39 lbs, $4.29/lb"),
    "chicken_wf": shelf("https://www.wholefoodsmarket.com/grocery/product/365-by-whole-foods-market-365-by-whole-foods-market-boneless-skinless-chicken-breast-b0787tjrc2",
                        "Whole Foods East Austin (pickup)", "365 Boneless Skinless Chicken Breast $5.99/lb"),
    "chicken_cm": shelf("https://www.centralmarket.com/product/central-market-air-chilled-boneless-skinless-chicken-breast/1588746",
                        "Central Market North Lamar", "Central Market Air-Chilled Boneless Skinless Chicken Breast $6.99/lb"),
    "tort_heb": shelf("https://www.heb.com/product-detail/h-e-b-original-fajita-flour-tortillas-10-ct/324984",
                      "H-E-B SoCo", "H-E-B Original Fajita Flour Tortillas, 10 ct, $1.34"),
    "tort_walmart": shelf("https://www.walmart.com/ip/Great-Value-Medium-Soft-Taco-Flour-Tortillas-17-5-oz-Bag-10-Count-Shelf-Stable/953466267",
                          "Walmart E Ben White Supercenter", "Great Value Medium Soft Taco Flour Tortillas, 10 Count, $1.98"),
    "tort_cm": shelf("https://www.centralmarket.com/product/central-market-all-natural-flour-tortillas-10-ct/411588",
                     "Central Market North Lamar", "Central Market All Natural Flour Tortillas, 10 ct, $2.99"),
    "tort_wf": shelf("https://www.wholefoodsmarket.com/grocery/product/365-by-whole-foods-market-365-by-whole-foods-market-flour-tortillas-family-pack-18-count-b09d8s7k36",
                     "Whole Foods East Austin (pickup)", "365 Flour Tortillas, 18 ct, $5.49 (no 10-count pack; 8 ct is $3.29). "
                     "Scaled to 10: $3.05"),
    "coffee_walmart": shelf("https://www.walmart.com/ip/Great-Value-Donut-Shop-100-Arabica-Medium-Roast-Ground-Coffee-12-oz/311974881",
                            "Walmart E Ben White Supercenter", "Great Value Donut Shop Medium Roast Ground Coffee, 12 oz, $6.38"),
    "coffee_wf": shelf("https://www.wholefoodsmarket.com/grocery/product/365-by-whole-foods-market-pleasant-morning-buzz-ground-coffee-medium-dark-roast-24-ounce-b01bl9wrko",
                       "Whole Foods East Austin (pickup)", "365 Medium-Dark Ground Coffee, 24 oz, $16.99 (no plain 12 oz bag). "
                       "Per 12 oz: $8.50"),
    "coffee_heb": shelf("https://www.heb.com/product-detail/cafe-ol-by-h-e-b-medium-roast-breakfast-blend-ground-coffee-12-oz/583163",
                        "H-E-B SoCo", "CAFE Olé by H-E-B Medium Roast Breakfast Blend Ground Coffee, 12 oz, $8.98"),
    "coffee_cm": shelf("https://www.centralmarket.com/product/cafe-ole-by-h-e-b-texas-pecan-medium-roast-ground-coffee-12-oz/583162",
                       "Central Market North Lamar", "CAFE Olé by H-E-B Texas Pecan Medium Roast Ground Coffee, 12 oz, $8.98 "
                       "(only store-brand 12 oz ground listed)"),
    "milk_heb": shelf("https://www.heb.com/product-detail/h-e-b-whole-milk-1-gal/314130", "H-E-B SoCo",
                      "H-E-B Whole Milk, 1 gal, $3.99"),
    "milk_cm": shelf("https://www.centralmarket.com/product/h-e-b-whole-milk-1-gal/314130", "Central Market North Lamar",
                     "H-E-B Whole Milk, 1 gal, $3.89"),
    "milk_walmart": shelf("https://www.walmart.com/ip/Great-Value-Whole-Vitamin-D-Milk-Gallon-Plastic-Jug-128-Fl-Oz/10450114",
                          "Walmart E Ben White Supercenter", "Great Value Whole Vitamin D Milk, Gallon, $3.74"),
    "milk_wf": shelf("https://www.wholefoodsmarket.com/grocery/product/365-by-whole-foods-market-whole-milk-gallon-128-fl-oz-b074h6r3pc", "Whole Foods East Austin (pickup)",
                     "365 Whole Milk, 128 fl oz, $5.69"),
}
BASKET_SRC = "Store sites, Austin stores selected, Dec 8, 2026"

post(id="r01-chicken-4-stores", day=8, slot="A", format="reel", series="smart_tip", series_label="AUSTIN PRICES",
     topic="Chicken breast per lb at 4 Austin stores: $2.23 to $6.99",
     hooks=[H("number", "Chicken breast in Austin... two twenty-three, or six ninety-nine a pound.", "Chicken: $2.23 or $6.99/lb"),
            H("question", "Why is chicken $2.23 a pound at one Austin store and $6.99 at another?", "$2.23 or $6.99 a pound?"),
            H("local", "I priced chicken breast at four Austin stores.", "Chicken at 4 Austin stores")], chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Boneless skinless breast, per pound"},
         {"visual": "bars", "screen": "Per lb, cheapest regular pack", "data": [
             {"label": "Walmart, E Ben White", "value": 2.23, "hi": True},
             {"label": "H-E-B, South Congress", "value": 4.29},
             {"label": "Whole Foods, East Austin", "value": 5.99},
             {"label": "Central Market, N Lamar", "value": 6.99}],
          "source": BASKET_SRC,
          "say": "So I looked up chicken breast at four Austin stores... Walmart? Two twenty-three a pound. "
                 "Central Market? Six ninety-nine."},
         {"visual": "fact", "screen": "Over 3x the price", "sub": "Walmart's was a Rollback. Central Market's is air-chilled.",
          "say": "That's more than three times the price. Walmart's was on Rollback... and Central Market's is air-chilled."},
         {"visual": "cta", "screen": "Where do you buy chicken?", "sub": "Tell us in the comments",
          "say": "So... where do you buy yours?"}],
     caption="Boneless skinless chicken breast, cheapest regular pack per lb, read on each store's site with the "
             "Austin store selected (Dec 8, 2026):\n\nWalmart E Ben White $2.23 (Rollback)\nH-E-B South Congress $4.29\n"
             "Whole Foods East Austin $5.99\nCentral Market North Lamar $6.99 (air-chilled)",
     cta="Where do you buy chicken, and what do you pay?",
     first_comment="Sources: walmart.com, heb.com, wholefoodsmarket.com and centralmarket.com with the Austin store "
                   "selected, Dec 8, 2026. Same numbers as our weekly basket tracker.",
     claims=[claim("chicken", "Chicken breast per lb: Walmart $2.23, H-E-B $4.29, Whole Foods $5.99, Central Market $6.99",
                   "price", BASKET8["chicken_walmart"], BASKET8["chicken_heb"], BASKET8["chicken_wf"], BASKET8["chicken_cm"])])

post(id="r02-tortillas-heb-beats-walmart", day=9, slot="A", format="reel", series="smart_tip", series_label="AUSTIN PRICES",
     topic="Flour tortillas, 10 ct, at 4 Austin stores: H-E-B $1.34 beat Walmart $1.98",
     hooks=[H("myth", "Walmart's the cheap one, right? Not on tortillas.", "H-E-B beat Walmart"),
            H("number", "Ten flour tortillas... a dollar thirty-four, or three oh five.", "10 tortillas: $1.34 or $3.05"),
            H("local", "I priced flour tortillas at four Austin stores.", "Tortillas at 4 Austin stores")], chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Flour tortillas, 10 count, cheapest store brand"},
         {"visual": "bars", "screen": "10 flour tortillas", "data": [
             {"label": "H-E-B, South Congress", "value": 1.34, "hi": True},
             {"label": "Walmart, E Ben White", "value": 1.98},
             {"label": "Central Market, N Lamar", "value": 2.99},
             {"label": "Whole Foods (18 ct, per 10)", "value": 3.05}],
          "source": BASKET_SRC,
          "say": "I checked four Austin stores... and H-E-B's ten-pack was a dollar thirty-four. Walmart's? A dollar ninety-eight."},
         {"visual": "fact", "screen": "64¢ less than Walmart", "sub": "Whole Foods only had 18 ct, so it's scaled to 10.",
          "say": "That's sixty-four cents under Walmart. Whole Foods only sells an eighteen-pack... so that one's scaled to ten."},
         {"visual": "cta", "screen": "Whose tortillas are best?", "sub": "Store brand or the good stuff?",
          "say": "Okay, real question... whose tortillas are actually the best?"}],
     caption="Flour tortillas, cheapest store-brand 10-count, read on each store's site with the Austin store "
             "selected (Dec 8, 2026):\n\nH-E-B South Congress $1.34\nWalmart E Ben White $1.98\nCentral Market North "
             "Lamar $2.99\nWhole Foods East Austin $3.05 (18 ct $5.49, scaled to 10)",
     cta="Whose tortillas are the best in Austin?",
     first_comment="Sources: heb.com, walmart.com, centralmarket.com and wholefoodsmarket.com with the Austin store "
                   "selected, Dec 8, 2026.",
     claims=[claim("tortillas", "10 flour tortillas: H-E-B $1.34, Walmart $1.98, Central Market $2.99, Whole Foods $3.05 "
                   "(18 ct scaled)", "price", BASKET8["tort_heb"], BASKET8["tort_walmart"], BASKET8["tort_cm"],
                   BASKET8["tort_wf"])])

post(id="r03-coffee-whole-foods", day=10, slot="A", format="reel", series="smart_tip", series_label="AUSTIN PRICES",
     topic="Store-brand ground coffee per 12 oz: Whole Foods $8.50 under H-E-B $8.98",
     hooks=[H("myth", "Whole Foods coffee... cheaper than H-E-B's?", "Whole Foods beat H-E-B?"),
            H("number", "Store-brand coffee: six thirty-eight to eight ninety-eight.", "Coffee: $6.38 to $8.98"),
            H("local", "I priced store-brand coffee at four Austin stores.", "Coffee at 4 Austin stores")], chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Store-brand ground coffee, per 12 oz"},
         {"visual": "bars", "screen": "Per 12 oz, store brand", "data": [
             {"label": "Walmart, E Ben White", "value": 6.38},
             {"label": "Whole Foods (24 oz bag)", "value": 8.50, "hi": True},
             {"label": "H-E-B, South Congress", "value": 8.98},
             {"label": "Central Market, N Lamar", "value": 8.98}],
          "source": BASKET_SRC,
          "say": "So I looked up store-brand coffee... and Whole Foods came in under H-E-B. Eight fifty for twelve ounces... "
                 "versus eight ninety-eight."},
         {"visual": "fact", "screen": "The catch: the big bag", "sub": "Whole Foods' 365 comes in 24 oz. Walmart was cheapest.",
          "say": "The catch? It's a twenty-four ounce bag. And Walmart still won at six thirty-eight."},
         {"visual": "cta", "screen": "What's in your coffee maker?", "sub": "Store brand or name brand?",
          "say": "So what's in your coffee maker right now?"}],
     caption="Cheapest store-brand ground coffee per 12 oz, read on each store's site with the Austin store selected "
             "(Dec 8, 2026):\n\nWalmart E Ben White $6.38\nWhole Foods East Austin $8.50 (365 24 oz bag $16.99)\n"
             "H-E-B South Congress $8.98 (CAFE Olé)\nCentral Market North Lamar $8.98 (CAFE Olé Texas Pecan)",
     cta="Store brand or name brand coffee?",
     first_comment="Sources: walmart.com, wholefoodsmarket.com, heb.com and centralmarket.com with the Austin store "
                   "selected, Dec 8, 2026. Whole Foods had no plain 12 oz bag, so its 24 oz price is halved.",
     claims=[claim("coffee", "Store-brand ground coffee per 12 oz: Walmart $6.38, Whole Foods $8.50 (24 oz scaled), "
                   "H-E-B $8.98, Central Market $8.98", "price", BASKET8["coffee_walmart"], BASKET8["coffee_wf"],
                   BASKET8["coffee_heb"], BASKET8["coffee_cm"])])

post(id="r04-milk-same-gallon", day=12, slot="A", format="reel", series="smart_tip", series_label="AUSTIN PRICES",
     topic="The same H-E-B whole milk gallon: $3.89 at Central Market, $3.99 at H-E-B",
     hooks=[H("myth", "The same H-E-B milk... was cheaper at Central Market.", "Same milk, cheaper at Central Market"),
            H("number", "A gallon of whole milk in Austin: three seventy-four to five sixty-nine.", "Milk: $3.74 to $5.69"),
            H("local", "I priced a gallon of whole milk at four Austin stores.", "Milk at 4 Austin stores")], chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Whole milk, 1 gallon, store brand"},
         {"visual": "bars", "screen": "1 gallon whole milk", "data": [
             {"label": "Walmart, E Ben White", "value": 3.74},
             {"label": "Central Market (H-E-B milk)", "value": 3.89, "hi": True},
             {"label": "H-E-B, South Congress", "value": 3.99},
             {"label": "Whole Foods, East Austin", "value": 5.69}],
          "source": BASKET_SRC,
          "say": "Okay, this one's weird. The exact same H-E-B gallon... three eighty-nine at Central Market. "
                 "Three ninety-nine at H-E-B."},
         {"visual": "fact", "screen": "Same jug. 10¢ less.", "sub": "Walmart was lowest. Whole Foods was $5.69.",
          "say": "Same jug, ten cents less. Walmart was lowest... and Whole Foods? Five sixty-nine."},
         {"visual": "cta", "screen": "Did you know that?", "sub": "Tell us what else is cheaper there",
          "say": "Did you know that? What else is cheaper there?"}],
     caption="Whole milk, 1 gallon, store brand, read on each store's site with the Austin store selected "
             "(Dec 8, 2026):\n\nWalmart E Ben White $3.74\nCentral Market North Lamar $3.89 (H-E-B Whole Milk)\n"
             "H-E-B South Congress $3.99 (H-E-B Whole Milk)\nWhole Foods East Austin $5.69",
     cta="Seen anything else cheaper at Central Market?",
     first_comment="Sources: walmart.com, centralmarket.com, heb.com and wholefoodsmarket.com with the Austin store "
                   "selected, Dec 8, 2026.",
     claims=[claim("milk", "H-E-B Whole Milk 1 gal: $3.89 at Central Market North Lamar, $3.99 at H-E-B SoCo; Walmart "
                   "$3.74; Whole Foods $5.69", "price", BASKET8["milk_cm"], BASKET8["milk_heb"], BASKET8["milk_walmart"],
                   BASKET8["milk_wf"])])

TACO8 = [shelf(u, st, ev) for u, st, ev in (
    ("https://www.heb.com/product-detail/h-e-b-grade-aa-cage-free-large-brown-eggs-12-ct/1011641", "H-E-B SoCo",
     "H-E-B Grade AA Cage Free Large Brown Eggs, 12 ct, $2.66"),
    ("https://www.walmart.com/ip/Great-Value-Large-White-Eggs-12-Count/145051970", "Walmart E Ben White Supercenter",
     "Great Value Large White Eggs, 12 Count, $1.97"),
    ("https://www.centralmarket.com/product/h-e-b-grade-aa-cage-free-large-brown-eggs-12-ct/1011641", "Central Market North Lamar",
     "H-E-B Grade AA Cage Free Large Brown Eggs, 12 ct, $2.66"),
    ('https://www.wholefoodsmarket.com/grocery/product/365-by-whole-foods-market-large-white-grade-a-eggs-12-ct-b074h73hvj', "Whole Foods East Austin (pickup)", "365 Large White Grade A Eggs, 12 ct, $3.99"),
    ('https://www.heb.com/product-detail/h-e-b-mild-cheddar-shredded-cheese-8-oz/127182', "H-E-B SoCo", "H-E-B Mild Cheddar Shredded Cheese, 8 oz, $2.98"),
    ('https://www.walmart.com/ip/Great-Value-Finely-Shredded-Mild-Cheddar-Cheese-8-oz/10452370', "Walmart E Ben White Supercenter", "Great Value Mild Cheddar Finely Shredded Cheese, 8 oz, $1.97"),
    ('https://www.centralmarket.com/product/h-e-b-sharp-cheddar-shredded-cheese-8-oz/123820', "Central Market North Lamar", "H-E-B Sharp Cheddar Shredded Cheese, 8 oz, $2.98"),
    ('https://www.wholefoodsmarket.com/grocery/product/365-by-whole-foods-market-365-by-whole-foods-market-shredded-mild-cheddar-8-oz-b07vm5hqcq', "Whole Foods East Austin (pickup)", "365 Shredded Mild Cheddar, 8 oz, $3.19"))]


# =========================================================== CLEAN PHOTO CAROUSELS (John, Dec 9 2026: default carousel look)
# Copies of the approved samples (content/samples/s05, s06). photo_seed keeps the same Pixabay picks John saw.
def _from_sample(sid, **kw):
    sp = yaml.safe_load((HERE / "samples" / f"{sid}.yaml").read_text())
    sp.pop("model", None)
    sp.update(photo_seed=sid, **kw)
    post(**sp)


_from_sample("s05-clean-farm-haul", id="g01-clean-farm-haul", day=13, slot="B",
             topic="Real food grown near Austin: farm eggs, beef and pork, where to get them and the price")
_from_sample("s06-clean-taco-math", id="g02-clean-taco-math", day=14, slot="B",
             topic="Two breakfast tacos priced at four Austin stores: $0.97 to $1.67",
             claims=[claim("taco", "Tortillas, eggs and cheddar at 4 Austin stores (Dec 8 basket); two tacos = 2 tortillas, "
                           "2 eggs, 1 oz cheddar", "price", BASKET8["tort_heb"], BASKET8["tort_walmart"], BASKET8["tort_cm"],
                           BASKET8["tort_wf"], *TACO8)])


# =========================================================== WEEKLY RUN DEC 13 (Sunday content run)
# The device browser was offline, so no H-E-B, Walmart or Central Market prices this run. This week's Tuesday tags
# Reel and Saturday tiers carousel use farm prices read today on each farm's own site; the H-E-B versions (f01, f03)
# and the taco math post (g02) move to Dec 22-26 and need a store-site re-check before they post.
# Trend scout picks used: Austin food gifts (pick 5), 2026 price recap (pick 3, twice).
D13 = "2026-12-13"


def farm(url, evidence):
    return src(url, "farm_documentation", "Seller's own site, read " + D13 + ": " + evidence, D13)


F13 = {
    "rich_eggs": farm("https://www.richardsonfarms.com/order-form",
                      "Free Range Chicken Eggs $8.00/dozen (1 dozen large brown), available. Orders by 12 pm Friday "
                      "for Saturday pickup at Barton Creek Farmer's Market (Sat 9am-1pm) or Wolf Ranch."),
    "rich_pork": farm("https://www.richardsonfarms.com/order-form",
                      "Smoked and Cured Bacon $15.50 (1 lb); Pan Sausage $14.50 (1 lb), both available."),
    "rich_beef": farm("https://www.richardsonfarms.com/order-form", "Grass-fed Ground Beef $15.50 (1 lb), available."),
    "coyote_eggs": farm("https://coyotecreekfarm.com/collections/all",
                        "Eggs 1 Dozen - Large $7.50; Eggs - 2.5 Dozen - Large $15.00. Online orders pick up Friday only."),
    "fh_beef": farm("https://farmhousedelivery.com/p/shop/addons/jumpto/ShopNav-beef-1",
                    "Dean & Peeler Premium Ground Angus Beef, 1 lb, $8.99; Chisholm Trail 100% Grass-Fed Ground Beef, "
                    "1 lb, $10.99."),
    "rrhoney": src("https://www.roundrockhoney.com/", "retailer_listing",
                   "Round Rock Honey's own site, read " + D13 + ": Honey (1lb) From $14; Vanilla Bean Honey (4oz) $5; "
                   "Miel Picante Honey (Hot Honey) (4oz) From $5. Store at 1308 Chisholm Trail Rd, Round Rock; free "
                   "home delivery in the Austin area with $25+ purchase.", D13),
}
FRED13 = {
    "eggs": src("https://fred.stlouisfed.org/data/APU0000708111.txt", "government_data",
                "BLS average price, eggs, grade A large, per dozen, US city average (via FRED, updated 2026-12-10): "
                "Dec 2025 2.712, Feb 2026 2.500, Apr 2.250, Jun 2.141, Aug 2.272, Oct 2.320, Nov 2.301.", D13),
    "beef": src("https://fred.stlouisfed.org/data/APU0000703112.txt", "government_data",
                "BLS average price, ground beef, 100% beef, per lb, US city average (via FRED, updated 2026-12-10): "
                "Dec 2025 6.687, Jun 2026 6.825, Aug 6.923, Nov 6.761.", D13),
}
FS13 = {
    "temps": src("https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures", "standard",
                 "Safe minimum internal temperatures: beef and pork roasts, steaks, chops 145°F, rest 3 minutes; raw "
                 "(fresh) ham 145°F, rest 3 minutes; precooked ham to reheat 165°F, and 'Reheat cooked hams packaged in "
                 "USDA-inspected plants to 140°F'; leftovers 165°F. Read " + D13, D13),
    "cold": src("https://www.foodsafety.gov/food-safety-charts/cold-food-storage-charts", "standard",
                "Cold food storage chart (fridge / freezer): ham, cooked, store-wrapped, slices, half or spiral cut 3 to "
                "5 days / 1 to 2 months; cooked store-wrapped whole 1 week / 1 to 2 months; fully cooked, vacuum sealed "
                "at plant, unopened 2 weeks or use-by / 1 to 2 months; fresh uncured uncooked 3 to 5 days / 6 months; "
                "cooked meat or poultry 3 to 4 days / 2 to 6 months; eggnog homemade 2 to 4 days / do not freeze; "
                "eggnog commercial 3 to 5 days / 6 months. Freezer times are for quality. Read " + D13, D13),
    "left": src("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/leftovers-and-food-safety",
                "standard", "FSIS leftovers: refrigerate within 2 hours; divide large amounts into shallow containers; "
                "'For whole roasts or hams, slice or cut them into smaller parts'; keep 3 to 4 days in the fridge or "
                "freeze 3 to 4 months; reheat to 165°F; bring sauces, soups and gravies to a rolling boil. Read " + D13,
                D13),
    "eggs": src("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/eggs/shell-eggs-farm-table",
                "standard", "FSIS shell eggs: use pasteurized eggs or egg products for recipes that call for raw or "
                "undercooked eggs; egg mixtures are safe at 160°F. Read " + D13, D13),
}
SRC13 = "Sources: FoodSafety.gov charts and USDA FSIS, checked Dec 13, 2026."

# ---- Tuesday tags Reel (farm prices this week)
post(id="f05-tags-farm-breakfast", day=13, slot="A", format="reel", style="tags", series="farm_price",
     series_label="AUSTIN FARM PRICES",
     topic="Price-tag Reel: a Richardson Farms breakfast priced item by item ($5.08 a plate)",
     hooks=[H("number", "A farm breakfast near Austin costs $5.08 a plate.", "Farm breakfast: $5.08"),
            H("question", "What does a breakfast straight from the farm cost?", "What does a farm breakfast cost?"),
            H("local", "I priced breakfast from Richardson Farms' order form.", "Breakfast from Richardson Farms")],
     chosen_hook=0, cta_keyword="MEAT",
     header="Farm breakfast", subheader="Priced on Richardson Farms' order form",
     items=[
         {"short": "2 eggs", "cost": "$1.33", "name": "Free Range Chicken Eggs, 1 dozen large brown, $8.00",
          "photo_query": "brown eggs basket farm", "say": "Two farm eggs... a dollar thirty-three."},
         {"short": "2 oz bacon", "cost": "$1.94", "name": "Smoked and Cured Bacon, 1 lb, $15.50",
          "photo_query": "cooked bacon strips", "photo_id": 4401891, "say": "Two ounces of smoked bacon, a dollar ninety-four."},
         {"short": "2 oz sausage", "cost": "$1.81", "name": "Pan Sausage, 1 lb, $14.50",
          "photo_query": "breakfast sausage", "photo_id": 8540697, "say": "And two ounces of pan sausage... a dollar eighty-one."}],
     plate_query="eggs bacon sausage breakfast plate", plate_line="The whole plate", total="$5.08",
     total_sub="per person, at farm prices", question="Worth it for a weekend breakfast?",
     source="Prices: richardsonfarms.com order form, Dec 13, 2026. Cost = price ÷ 12 eggs or ÷ 16 oz.",
     say_intro="I priced a breakfast off Richardson Farms' order form...",
     say_plate="The whole plate? Five oh eight. Worth it for a weekend breakfast?",
     caption="2 eggs $1.33 + 2 oz smoked bacon $1.94 + 2 oz pan sausage $1.81 = $5.08 a plate.\n\nPrices from "
             "Richardson Farms' order form on Dec 13, 2026: eggs $8.00 a dozen, bacon $15.50/lb, pan sausage "
             "$14.50/lb. Order by Friday noon, pick up Saturday at Barton Creek Farmers Market.",
     cta="Would you pay farm prices for breakfast?",
     first_comment="Source: richardsonfarms.com/order-form, read Dec 13, 2026. Per-item cost = package price ÷ 12 "
                   "eggs or ÷ 16 oz.",
     claims=[claim("eggs", "Richardson Farms eggs $8.00 a dozen, $0.67 an egg", "price", F13["rich_eggs"]),
             claim("pork", "Richardson Farms smoked bacon $15.50/lb, pan sausage $14.50/lb", "price", F13["rich_pork"])])

# ---- Saturday tiers carousel (farm prices this week)
post(id="f06-tiers-farm-meat", day=17, slot="B", format="carousel", style="tiers", series="farm_price",
     series_label="AUSTIN FARM PRICES", cta_keyword="MEAT",
     topic="Budget, middle or splurge from Austin-area farms: eggs and ground beef by unit price",
     hooks=[H("number", "Farm eggs and beef: budget, middle or splurge?", "Farm food: budget or splurge?"),
            H("question", "Is farm beef always $15 a pound?", "Is farm beef always $15/lb?"),
            H("local", "Three farm prices for eggs and beef near Austin.", "3 farm prices near Austin")], chosen_hook=0,
     source="Each farm's own site, Dec 13, 2026",
     slides=[
         {"type": "gen_photo", "photo": "raw-ground-beef-bacon-chicken",
          "sub": "Budget, middle or splurge? Farm eggs and beef near Austin"},
         {"type": "tiers", "title": "Farm eggs", "photo_query": "brown eggs", "columns": [
             {"photo_query": "brown eggs carton", "price": "$6.00", "unit": "per dozen",
              "name": "Coyote Creek Farm, 2.5 dozen large, $15.00"},
             {"photo_query": "brown eggs", "price": "$7.50", "unit": "per dozen",
              "name": "Coyote Creek Farm, 1 dozen large"},
             {"photo_query": "brown eggs basket", "price": "$8.00", "unit": "per dozen",
              "name": "Richardson Farms, 1 dozen large brown"}],
          "takeaway": "Buy the 2.5 dozen and save $1.50 a dozen"},
         {"type": "tiers", "title": "Ground beef", "photo_query": "raw ground beef", "columns": [
             {"photo_query": "raw ground beef", "photo_id": 783564, "price": "$8.99", "unit": "per lb",
              "name": "Farmhouse Delivery, Dean & Peeler Angus, 1 lb"},
             {"photo_query": "raw ground beef", "photo_id": 6018373, "price": "$10.99", "unit": "per lb",
              "name": "Farmhouse Delivery, Chisholm Trail grass-fed, 1 lb"},
             {"photo_query": "raw minced beef", "photo_id": 1747907, "price": "$15.50", "unit": "per lb",
              "name": "Richardson Farms grass-fed, 1 lb"}],
          "takeaway": "Grass-fed ranges from $10.99 to $15.50 a pound"},
         {"type": "cta", "title": "Want every farm price?", "body": "Comment MEAT and we'll send our free Austin meat guide."}],
     caption="Farm eggs and ground beef near Austin, three price tiers each, all read on the farms' own sites on "
             "Dec 13, 2026.\n\nEggs: Coyote Creek 2.5 dozen $15.00 ($6.00 a dozen), Coyote Creek 1 dozen $7.50, "
             "Richardson Farms $8.00.\nGround beef: Farmhouse Delivery Angus $8.99/lb, Chisholm Trail grass-fed "
             "$10.99/lb, Richardson Farms grass-fed $15.50/lb.",
     cta="Which one would you splurge on?",
     first_comment="Sources: coyotecreekfarm.com, farmhousedelivery.com and richardsonfarms.com, read Dec 13, 2026.",
     claims=[claim("eggs", "Farm eggs $6.00 / $7.50 / $8.00 a dozen", "price", F13["coyote_eggs"], F13["rich_eggs"]),
             claim("beef", "Ground beef $8.99 / $10.99 / $15.50 per lb", "price", F13["fh_beef"], F13["rich_beef"])])

# ---- Trend pick 5: Austin food gifts under $20 (clean look, AI cover)
post(id="g03-gifts-under-20", day=14, slot="B", format="carousel", style="clean", series="farm_price",
     series_label="LOCAL FOOD", cta_keyword="GUIDE",
     topic="Last-minute Austin food gifts under $20 from a local beekeeper and farms",
     hooks=[H("local", "Austin food gifts under $20, from real farms.", "austin food gifts under $20"),
            H("number", "Four local food gifts, all under $20.", "4 local gifts under $20"),
            H("question", "Need a last-minute gift that's actually local?", "last-minute local gift?")], chosen_hook=0,
     slides=[
         {"type": "gen_photo", "photo": "pecans-and-honey", "sub": "Honey, bacon and eggs from around Austin"},
         {"type": "clean_photo", "title": "a pound of local honey", "tag": "Round Rock Honey · from $14",
          "photo_query": "honey jar dipper"},
         {"type": "clean_photo", "title": "vanilla bean honey", "tag": "Round Rock Honey · $5 for 4 oz",
          "photo_query": "honey spoon"},
         {"type": "clean_photo", "title": "a pound of farm bacon", "tag": "Richardson Farms · $15.50",
          "photo_query": "raw bacon slices", "photo_id": 1110577},
         {"type": "clean_photo", "title": "2.5 dozen farm eggs", "tag": "Coyote Creek Farm · $15",
          "photo_query": "brown eggs basket"},
         {"type": "where", "title": "where to get it in austin", "rows": [
             {"name": "Round Rock Honey", "detail": "Store in Round Rock, Mon-Fri 10-5, Sat 10-1. Free Austin delivery over $25.",
              "price": "from $14", "unit": "1 lb honey"},
             {"name": "Richardson Farms", "detail": "Order by Friday noon, pick up Saturday at Barton Creek market.",
              "price": "$15.50", "unit": "1 lb bacon"},
             {"name": "Coyote Creek Farm", "detail": "Order online, pick up Friday at the farm in Elgin.",
              "price": "$15.00", "unit": "2.5 dozen"}],
          "source": "Prices from each seller's own site, Dec 13, 2026."}],
     caption="Four food gifts under $20 from around Austin, priced on each seller's own site on Dec 13, 2026.\n\n"
             "Round Rock Honey: 1 lb honey from $14, vanilla bean honey 4 oz $5\nRichardson Farms: smoked bacon "
             "$15.50/lb (order by Friday noon, Saturday pickup at Barton Creek)\nCoyote Creek Farm: 2.5 dozen eggs "
             "$15 (Friday pickup in Elgin)",
     cta="Send this to whoever still needs a gift.",
     first_comment="Sources: roundrockhoney.com, richardsonfarms.com/order-form and coyotecreekfarm.com, read Dec 13, 2026.",
     claims=[claim("honey", "Round Rock Honey 1 lb from $14, vanilla bean 4 oz $5", "price", F13["rrhoney"]),
             claim("bacon", "Richardson Farms bacon $15.50/lb; order by Friday noon", "price", F13["rich_pork"]),
             claim("eggs", "Coyote Creek 2.5 dozen eggs $15.00, Friday pickup", "price", F13["coyote_eggs"])])

# ---- Trend pick 3: 2026 price recap (BLS averages)
post(id="v24-eggs-down-beef-flat", day=23, slot="A", format="reel", series="smart_tip", series_label="2026 PRICES",
     topic="2026 in grocery prices: eggs fell 15%, ground beef barely moved (BLS averages)",
     hooks=[H("myth", "Eggs got cheaper this year. Beef didn't.", "Eggs got cheaper. Beef didn't."),
            H("number", "Eggs: down 41 cents a dozen in 2026.", "Eggs: down 41¢ a dozen"),
            H("question", "Did groceries get cheaper this year?", "Did groceries get cheaper?")], chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "US average prices, Dec 2025 vs Nov 2026"},
         {"visual": "bars", "screen": "Eggs, a dozen", "data": [
             {"label": "Dec 2025", "value": 2.71},
             {"label": "Nov 2026", "value": 2.30, "hi": True}],
          "source": "BLS average price, grade A large eggs, US city average (FRED)",
          "say": "Okay so... eggs actually got cheaper this year. Two seventy-one a dozen last December... two thirty now."},
         {"visual": "bars", "screen": "Ground beef, a pound", "data": [
             {"label": "Dec 2025", "value": 6.69},
             {"label": "Nov 2026", "value": 6.76, "hi": True}],
          "source": "BLS average price, ground beef 100% beef, US city average (FRED)",
          "say": "Ground beef? Six sixty-nine... to six seventy-six. It barely moved."},
         {"visual": "cta", "screen": "Which one did you feel?", "sub": "Eggs or beef?",
          "say": "So which one did you actually feel this year?"}],
     caption="US average prices from the Bureau of Labor Statistics, December 2025 vs November 2026:\n\nEggs, grade A "
             "large: $2.71 to $2.30 a dozen (down 15%)\nGround beef, 100% beef: $6.69 to $6.76 a pound (up 1%)\n\n"
             "These are national averages, not Austin shelf prices.",
     cta="Which price did you notice most this year?",
     first_comment="Source: BLS average price data via FRED (series APU0000708111 and APU0000703112), updated Dec 10, 2026.",
     claims=[claim("eggs", "US average grade A large eggs $2.712 Dec 2025, $2.301 Nov 2026", "general", FRED13["eggs"]),
             claim("beef", "US average ground beef $6.687/lb Dec 2025, $6.761/lb Nov 2026", "general", FRED13["beef"])])

post(id="v25-egg-prices-every-month", day=25, slot="A", format="reel", series="smart_tip", series_label="2026 PRICES",
     topic="The price of a dozen eggs through 2026, every other month (BLS averages)",
     hooks=[H("number", "Here's what eggs cost through 2026.", "Eggs, all of 2026"),
            H("myth", "Egg prices bottomed out in June. Then they climbed.", "Eggs bottomed out in June"),
            H("question", "When were eggs cheapest this year?", "When were eggs cheapest?")], chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "US average, grade A large, per dozen"},
         {"visual": "bars", "screen": "A dozen eggs, 2026", "data": [
             {"label": "Dec 2025", "value": 2.71},
             {"label": "Feb 2026", "value": 2.50},
             {"label": "Apr 2026", "value": 2.25},
             {"label": "Jun 2026", "value": 2.14, "hi": True},
             {"label": "Aug 2026", "value": 2.27},
             {"label": "Nov 2026", "value": 2.30}],
          "source": "BLS average price, grade A large eggs, US city average (FRED)",
          "say": "Here's a dozen eggs through the year... two seventy-one last December, sliding every month... "
                 "down to two fourteen in June. Then? Back up to two thirty."},
         {"visual": "fact", "screen": "Cheapest: June, $2.14", "sub": "National average, not an Austin shelf price",
          "say": "So June was the bottom. Two fourteen."},
         {"visual": "cta", "screen": "What did you pay this week?", "sub": "Tell us your store",
          "say": "What did you pay for eggs this week?"}],
     caption="A dozen grade A large eggs, US average price from the Bureau of Labor Statistics:\n\nDec 2025 $2.71\n"
             "Feb 2026 $2.50\nApr 2026 $2.25\nJun 2026 $2.14 (low)\nAug 2026 $2.27\nNov 2026 $2.30\n\nNational "
             "averages, not Austin shelf prices.",
     cta="What did you pay for a dozen this week, and where?",
     first_comment="Source: BLS average price data via FRED (series APU0000708111), updated Dec 10, 2026.",
     claims=[claim("eggs", "US average grade A large eggs by month, Dec 2025 to Nov 2026", "general", FRED13["eggs"])])

# ---- Christmas Day carousel: store the leftovers
post(id="v26-store-christmas-leftovers", day=23, slot="B", format="carousel", series="smart_tip",
     topic="Store it right: ham, roast and eggnog leftovers (FoodSafety.gov, FSIS)",
     hooks=[H("number", "Spiral ham leftovers: 3 to 5 days.", "Spiral ham: 3 to 5 days"),
            H("question", "How long does the Christmas ham last?", "How long does the ham last?"),
            H("warning", "Slice the ham before it goes in the fridge.", "Slice it before the fridge")], chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "gen_photo", "photo": "holiday-ham-dinner", "sub": "How long Christmas leftovers last"},
         {"type": "store", "title": "Spiral, sliced or half ham", "fridge": "3 to 5 days", "freezer": "1 to 2 months",
          "tip": "Cooked, store-wrapped.", "source": ST},
         {"type": "store", "title": "Whole cooked ham", "fridge": "1 week", "freezer": "1 to 2 months",
          "tip": "Vacuum sealed and unopened: 2 weeks or the use-by date.", "source": ST},
         {"type": "store", "title": "Roast, turkey and other cooked meat", "fridge": "3 to 4 days",
          "freezer": "2 to 6 months", "source": ST},
         {"type": "store", "title": "Homemade eggnog", "fridge": "2 to 4 days", "freezer": "Don't freeze",
          "tip": "Store-bought eggnog: 3 to 5 days in the fridge.", "source": ST},
         {"type": "text", "title": "Fridge it within 2 hours",
          "body": "Split big batches into shallow containers. Slice whole roasts and hams into smaller parts first.",
          "source": "USDA FSIS leftovers guide"},
         {"type": "cta", "title": "Which leftover should we do next?", "body": KEYWORD_CTA}],
     caption=tcap("How long Christmas leftovers last in the fridge and freezer.", "storage times",
                  [("Spiral, sliced or half ham", "3 to 5 days in the fridge, 1 to 2 months frozen."),
                   ("Whole cooked ham", "1 week in the fridge; vacuum sealed and unopened, 2 weeks or the use-by date."),
                   ("Cooked meat", "3 to 4 days in the fridge, 2 to 6 months frozen."),
                   ("Homemade eggnog", "2 to 4 days; don't freeze it.")],
                  "Get leftovers in the fridge within 2 hours, in shallow containers. Freezer times are for quality."),
     cta=KEYWORD_CTA,
     first_comment="Sources: FoodSafety.gov Cold Food Storage Chart and USDA FSIS Leftovers and Food Safety, checked "
                   "Dec 13, 2026.",
     claims=[claim("store", "Fridge and freezer times for ham, cooked meat and eggnog", "definition", FS13["cold"]),
             claim("left", "Refrigerate within 2 hours, shallow containers, slice hams", "definition", FS13["left"])])


# ---- TikTok slot C (photo carousels), Dec 21-27
def safety_c13(pid, day, topic, hooks, beats, caption, claim_text, source):
    post(id=pid, day=day, slot="C", format="reel", series="smart_tip", topic=topic, hashtags=TT_TAGS,
         hooks=[H(*h) for h in hooks],
         beats=[{"visual": "title", "say": "", "screen": "", "sub": topic}]
               + [{"visual": "fact", "kicker": k, "screen": sc, "say": sa} for k, sc, sa in beats]
               + [{"visual": "cta", "screen": "Send this to whoever's cooking", "sub": FOLLOW,
                   "say": "Send this to whoever's cooking."}],
         caption=caption, cta="Follow for more grocery tips.", first_comment=SRC13,
         claims=[claim("fs", claim_text, "definition", source)])


safety_c13("c19-reheat-ham", 19, "What temperature to reheat a cooked ham",
           [("number", "A fully cooked ham only needs 140°F.", "Cooked ham: 140°F"),
            ("question", "Reheating the Christmas ham? Here's the number.", "Reheating the ham?"),
            ("warning", "Not every ham stops at 140°F.", "Not every ham stops at 140°F")],
           [("Plant-packaged", "140°F", "A cooked ham packaged in a USDA-inspected plant? Reheat it to one forty."),
            ("Any other cooked ham", "165°F", "Any other precooked ham goes to one sixty-five."),
            ("How to tell", "Thermometer in the thickest part", "Check it with a thermometer in the thickest part.")],
           "FoodSafety.gov: reheat cooked hams packaged in USDA-inspected plants to 140°F; other precooked ham to 165°F.",
           "Reheat plant-packaged cooked ham to 140F; other precooked ham to 165F", FS13["temps"])
safety_c13("c20-fresh-ham-roast", 20, "Fresh ham or a beef roast: the temperature and the rest",
           [("number", "145°F, then rest it 3 minutes.", "145°F + 3 minute rest"),
            ("question", "Cooking a fresh ham or a roast this year?", "Fresh ham or roast?"),
            ("myth", "Pork doesn't need to be cooked gray.", "Pork doesn't need to be gray")],
           [("Fresh ham", "145°F", "A raw, fresh ham is done at one forty-five."),
            ("Beef or pork roast", "145°F", "Same number for a beef or pork roast."),
            ("Then", "Rest 3 minutes", "Then let it rest three minutes before you slice.")],
           "FoodSafety.gov: fresh (raw) ham and beef or pork roasts are safe at 145°F with a 3-minute rest.",
           "Fresh ham and roasts 145F with 3-minute rest", FS13["temps"])
safety_c13("c21-spiral-ham-days", 21, "How long spiral ham lasts in the fridge",
           [("number", "Spiral ham: 3 to 5 days in the fridge.", "Spiral ham: 3 to 5 days"),
            ("question", "How long is the leftover ham good for?", "How long is leftover ham good?"),
            ("local", "Bought a spiral ham for Christmas? Read this.", "Bought a spiral ham?")],
           [("Spiral or sliced", "3 to 5 days", "A spiral, sliced or half ham keeps three to five days in the fridge."),
            ("Whole cooked ham", "1 week", "A whole one keeps a week."),
            ("Freezer", "1 to 2 months", "Freeze it and it's best within one to two months.")],
           "FoodSafety.gov cold storage chart: cooked store-wrapped spiral, sliced or half ham 3 to 5 days in the "
           "fridge, whole 1 week, 1 to 2 months frozen.", "Ham fridge and freezer times", FS13["cold"])
safety_c13("c22-eggnog", 22, "Homemade eggnog: how long it lasts and the egg rule",
           [("number", "Homemade eggnog lasts 2 to 4 days.", "Homemade eggnog: 2-4 days"),
            ("question", "Making eggnog from scratch this year?", "Making eggnog from scratch?"),
            ("warning", "Don't freeze homemade eggnog.", "Don't freeze homemade eggnog")],
           [("Raw-egg recipe?", "Use pasteurized eggs", "If the recipe uses raw eggs, use pasteurized eggs."),
            ("Or cook it", "Egg mix to 160°F", "Or cook the egg mixture to one sixty."),
            ("Fridge", "2 to 4 days", "Then it keeps two to four days. Don't freeze it.")],
           "USDA FSIS and FoodSafety.gov: use pasteurized eggs for raw-egg recipes or cook the egg mixture to 160°F; "
           "homemade eggnog keeps 2 to 4 days in the fridge and shouldn't be frozen.",
           "Pasteurized eggs or 160F; homemade eggnog 2-4 days", FS13["eggs"])
safety_c13("c23-two-hours-shallow", 23, "Christmas dinner leftovers: the 2-hour rule and shallow containers",
           [("number", "Two hours. Then the leftovers go in the fridge.", "2 hours, then the fridge"),
            ("question", "Is the ham still sitting on the counter?", "Ham still on the counter?"),
            ("warning", "Don't put the whole roast in the fridge in one piece.", "Don't fridge the roast whole")],
           [("Clock", "Fridge within 2 hours", "USDA says get leftovers in the fridge within two hours."),
            ("Big batches", "Shallow containers", "Split big batches into shallow containers."),
            ("Roasts and hams", "Slice them first", "And slice whole roasts and hams into smaller parts first.")],
           "USDA FSIS: refrigerate leftovers within 2 hours, divide large amounts into shallow containers, and slice "
           "whole roasts or hams into smaller parts.", "2-hour rule, shallow containers, slice hams", FS13["left"])
safety_c13("c24-reheat-165-gravy", 24, "Reheating leftovers: 165°F, and gravy goes to a boil",
           [("number", "Leftovers: reheat to 165°F.", "Reheat to 165°F"),
            ("question", "Warming up yesterday's gravy?", "Warming up the gravy?"),
            ("warning", "Warm isn't the same as reheated.", "Warm isn't reheated")],
           [("Leftovers", "165°F", "Reheat leftovers to one sixty-five."),
            ("Gravy, soup, sauce", "Rolling boil", "Gravy, soups and sauces? Bring them to a rolling boil."),
            ("Check", "Use a thermometer", "A thermometer is the only way to know.")],
           "USDA FSIS: reheat leftovers to 165°F; bring sauces, soups and gravies to a rolling boil.",
           "Reheat to 165F; gravy to a rolling boil", FS13["left"])
safety_c13("c25-leftovers-freeze", 25, "Leftovers: 3 to 4 days, or freeze them",
           [("number", "Leftovers: 3 to 4 days in the fridge.", "Leftovers: 3 to 4 days"),
            ("question", "Still eating Christmas leftovers?", "Still eating leftovers?"),
            ("myth", "Freezing leftovers doesn't make them unsafe.", "Freezing is safe")],
           [("Fridge", "3 to 4 days", "Leftovers keep three to four days in the fridge."),
            ("Freezer", "3 to 4 months for best taste", "Freeze them and they taste best within three to four months."),
            ("Thawed?", "Use within 3 to 4 days", "Once thawed, eat them within three to four days.")],
           "USDA FSIS: leftovers keep 3 to 4 days in the fridge or 3 to 4 months frozen; frozen leftovers stay safe "
           "but lose quality; use thawed leftovers within 3 to 4 days.", "Leftovers 3-4 days, freeze 3-4 months",
           FS13["left"])

# ---- Moves (Dec 13): H-E-B posts wait for a store re-check; gapped posts go to the end.
_MOVES13 = {"f01-tags-heb-breakfast": 20, "f03-tiers-heb-breakfast": 24, "g02-clean-taco-math": 21,
            "d09a-grass-fed": 33, "v19-wtf-terms": 37, "d15b-peanut-butter-labels": 35, "d14a-two-week-recap": 36,
            "d12a-brown-vs-white": 24}
for _p in POSTS:
    if _p["id"] in _MOVES13:
        _p["day"] = _MOVES13[_p["id"]]


# =========================================================== WEEKLY RUN DEC 20 (Sunday content run)
# The device browser was offline again: no store-site prices. Tags/tiers use farm prices read today on each farm's
# own site (valid through Dec 27) or BLS national averages via FRED (labelled as national, not Austin shelf prices).
# Trend picks used: New Year's lucky foods (Instacart data), countdown best-for-last, 2026 recap one stat per beat.
D20 = "2026-12-20"


def farm20(url, evidence):
    return src(url, "farm_documentation", "Seller's own site, read " + D20 + ": " + evidence, D20)


F20 = {
    "rich_eggs": farm20("https://www.richardsonfarms.com/order-form",
                        "Free Range Chicken Eggs $8.00/dozen, in stock. Orders by 12 pm Friday for Saturday pickup."),
    "rich_pork": farm20("https://www.richardsonfarms.com/order-form",
                        "Smoked and Cured Bacon $15.50 (1 lb); Pan Sausage $14.50 (1 lb); Ground Pork $14.50 (1 lb), in stock."),
    "rich_beef": farm20("https://www.richardsonfarms.com/order-form",
                        "Grass-fed Ground Beef $15.50 (1 lb); Skirt Steak $15.50/lb (1.5 lb); Boneless Ribeye Steak "
                        "$35.50/lb (1.5 lb); Fillet Mignon $49.50/lb (0.5-1 lb), all in stock."),
    "coyote_eggs": farm20("https://coyotecreekfarm.com/collections/all",
                          "Eggs - 2.5 Dozen - Large $15.00, in stock; Eggs 1 Dozen - Large $7.50. Online orders pick up "
                          "Friday only."),
    "fh_beef": farm20("https://farmhousedelivery.com/p/shop/addons/jumpto/ShopNav-beef-1",
                      "Dean & Peeler Premium Ground Angus Beef, 1 lb, $8.99; Chisholm Trail 100% Grass-Fed Ground Beef, "
                      "1 lb, $10.99; Heritage Ground Pork, 5 lb, $29.99."),
    "mother": farm20("https://motheracres.com/products/grass-fed-ground-beef", "Grass Fed Ground Beef, 1 pound, $10.99."),
    "shirttail_pork": farm20("https://shirttailcreekfarm.com/collections/ground-pork-new-menu/products/ground-pork",
                             "Ground Pastured Pork, 1 LB Pack, $10.99, in stock."),
}


def fred(series, title, values):
    return src("https://fred.stlouisfed.org/data/" + series + ".txt", "government_data",
               "BLS average price via FRED, " + title + ", US city average (read " + D20 + "): " + values, D20)


B20 = {
    "eggs": fred("APU0000708111", "eggs, grade A large, per dozen", "Dec 2025 2.712; Nov 2026 2.301"),
    "beef": fred("APU0000703112", "ground beef 100% beef, per lb", "Dec 2025 6.687; Nov 2026 6.761"),
    "bacon": fred("APU0000704111", "bacon, sliced, per lb", "Dec 2025 6.760; Nov 2026 6.359"),
    "chx_whole": fred("APU0000706111", "chicken, fresh, whole, per lb", "Dec 2025 2.020; Nov 2026 2.014"),
    "chx_breast": fred("APU0000FF1101", "chicken breast, boneless, per lb", "Dec 2025 4.153; Nov 2026 4.021"),
    "chx_legs": fred("APU0000706212", "chicken legs, bone-in, per lb", "Dec 2025 1.725; Nov 2026 1.698"),
    "chuck": fred("APU0000703213", "chuck roast, USDA Choice, boneless, per lb", "Oct 2026 9.083 (latest)"),
    "sirloin": fred("APU0000703613", "steak, sirloin, USDA Choice, boneless, per lb", "Oct 2026 13.848 (latest)"),
    "bread": fred("APU0000702111", "bread, white, pan, per lb", "Dec 2025 1.833; Nov 2026 1.875"),
    "milk": fred("APU0000709112", "milk, fresh, whole, fortified, per gallon", "Dec 2025 4.047; Nov 2026 4.187"),
    "coffee": fred("APU0000717311", "coffee, 100%, ground roast, per lb", "Dec 2025 9.053; Nov 2026 9.329"),
    "butter": fred("APU0000FS1101", "butter, stick, per lb", "Dec 2025 4.408; Nov 2026 3.727"),
}
FSD20 = {
    "dating": src("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/food-product-dating",
                  "standard", "FSIS Food Product Dating (read " + D20 + "): Best if Used By is about flavor or quality, "
                  "'not a purchase or safety date'; Sell-By 'tells the store how long to display the product'; Use-By is "
                  "the last date for peak quality, 'not a safety date except for when used on infant formula'; Freeze-By "
                  "'not a purchase or safety date'; 'Except for infant formula, product dating is not required by Federal "
                  "regulations'; past the date, food 'should still be safe and wholesome if handled properly until the time "
                  "spoilage is evident'.", D20),
    "cold": src("https://www.foodsafety.gov/food-safety-charts/cold-food-storage-charts", "standard",
                "Cold food storage chart (read " + D20 + "), fridge / freezer: hot dogs opened 1 week / 1-2 months, "
                "unopened 2 weeks / 1-2 months; luncheon meat opened or deli sliced 3-5 days / 1-2 months, unopened 2 "
                "weeks; bacon 1 week / 1 month; raw sausage 1-2 days / 1-2 months; soups and stews 3-4 days / 2-3 months; "
                "cooked meat or poultry 3-4 days / 2-6 months; pizza 3-4 days / 1-2 months; raw ground meats 1-2 days / "
                "3-4 months; steaks, chops, roasts 3-5 days / 4-12 months; raw whole chicken or turkey 1-2 days / 1 year, "
                "pieces 1-2 days / 9 months; salads (egg, chicken, tuna, macaroni) 3-4 days / does not freeze well; "
                "frozen foods kept at 0°F can be kept indefinitely.", D20),
    "instacart": src("https://company.instacart.com/data-trends/new-years-eve-lucky-foods", "survey",
                     "Instacart lucky foods data, last updated Dec 15, 2026 (orders from the end of 2025), read " + D20 +
                     ": canned black-eyed peas +2,959% on Dec 31, +279% Dec 26, +2,669% Jan 1; collards +740%; canned "
                     "greens +842%; black-eyed peas by state vs national share: Texas +169%; 10 states, all in the South, "
                     "at least double the national share.", D20),
}
SRC20 = "Sources: USDA FSIS and FoodSafety.gov, checked Dec 20, 2026."

# ---- d11b: drop the retired How It Was Raised label (weekly review, Dec 20)
for _p in POSTS:
    if _p["id"] == "d11b-hens-four-questions":
        _p["series"], _p["series_label"] = "label_breakdown", SERIES["label_breakdown"]

# ---- Tuesday Dec 22 tags Reel: Christmas breakfast for four from the farm
post(id="f07-tags-farm-christmas-breakfast", day=20, slot="A", format="reel", style="tags", series="farm_price",
     series_label="AUSTIN FARM PRICES", cta_keyword="MEAT",
     topic="Price-tag Reel: Christmas breakfast for four from Austin-area farms ($34.00, $8.50 a person)",
     hooks=[H("number", "Christmas breakfast for four, straight from the farm: $34.", "Farm Christmas breakfast: $34"),
            H("question", "What does a farm Christmas breakfast cost?", "What does it cost from the farm?"),
            H("local", "I priced Christmas breakfast from two farms near Austin.", "Breakfast from 2 Austin farms")],
     chosen_hook=0,
     header="Christmas breakfast for 4", subheader="Coyote Creek and Richardson Farms prices",
     items=[
         {"short": "8 eggs", "cost": "$4.00", "name": "Coyote Creek Farm, 2.5 dozen large, $15.00",
          "photo_query": "eggs carton", "photo_id": 379406, "say": "Eight farm eggs... four dollars."},
         {"short": "1 lb bacon", "cost": "$15.50", "name": "Richardson Farms smoked bacon, 1 lb",
          "photo_query": "cooked bacon strips", "photo_id": 4401891, "say": "A pound of smoked bacon, fifteen fifty."},
         {"short": "1 lb sausage", "cost": "$14.50", "name": "Richardson Farms pan sausage, 1 lb",
          "gen": "pork-sausage-plate", "say": "And a pound of pan sausage... fourteen fifty."}],
     plate_query="eggs bacon sausage breakfast plate", plate_line="Breakfast for four", total="$34.00",
     total_sub="$8.50 a person, at farm prices", question="Would you splurge for Christmas?",
     source="Prices: coyotecreekfarm.com and richardsonfarms.com, Dec 20, 2026. Eggs = $15 ÷ 30 × 8.",
     say_intro="Okay, Christmas breakfast for four... all from farms near Austin.",
     say_plate="Thirty-four dollars. That's eight fifty a person. Would you splurge for Christmas?",
     caption="8 eggs $4.00 + 1 lb smoked bacon $15.50 + 1 lb pan sausage $14.50 = $34.00 for four, $8.50 a person."
             "\n\nPrices read Dec 20, 2026: Coyote Creek Farm 2.5 dozen eggs $15 (Friday pickup in Elgin), Richardson "
             "Farms bacon $15.50/lb and pan sausage $14.50/lb (order by Friday noon, Saturday pickup at Barton Creek).",
     cta="Farm breakfast or store breakfast this Christmas?",
     first_comment="Sources: coyotecreekfarm.com and richardsonfarms.com/order-form, read Dec 20, 2026.",
     claims=[claim("eggs", "Coyote Creek 2.5 dozen large eggs $15.00", "price", F20["coyote_eggs"]),
             claim("pork", "Richardson bacon $15.50/lb, pan sausage $14.50/lb", "price", F20["rich_pork"])])

# ---- Saturday Dec 26 tiers: farm steak, ground beef, ground pork
post(id="f08-tiers-farm-steak-beef-pork", day=24, slot="B", format="carousel", style="tiers", series="farm_price",
     series_label="AUSTIN FARM PRICES", cta_keyword="MEAT",
     topic="Budget, middle or splurge from Austin-area farms: steak, ground beef and ground pork per lb",
     hooks=[H("number", "Farm steak: $15.50 or $49.50 a pound?", "Farm steak: $15.50 or $49.50?"),
            H("question", "New Year's dinner: budget, middle or splurge?", "Budget, middle or splurge?"),
            H("local", "Three farm prices for each, all near Austin.", "3 farm prices near Austin")], chosen_hook=0,
     source="Each farm's own site, Dec 20, 2026",
     slides=[
         {"type": "gen_photo", "photo": "raw-ground-beef-bacon-chicken",
          "sub": "Budget, middle or splurge? Farm meat near Austin"},
         {"type": "tiers", "title": "Steak", "photo_query": "raw steak", "columns": [
             {"photo_query": "raw skirt steak", "price": "$15.50", "unit": "per lb", "name": "Richardson Farms skirt steak"},
             {"photo_query": "raw ribeye steak", "price": "$35.50", "unit": "per lb",
              "name": "Richardson Farms boneless ribeye"},
             {"photo_query": "filet mignon raw", "price": "$49.50", "unit": "per lb",
              "name": "Richardson Farms filet mignon"}],
          "takeaway": "Same farm, over 3x per pound"},
         {"type": "tiers", "title": "Ground beef", "photo_query": "raw ground beef", "columns": [
             {"photo_query": "raw ground beef", "photo_id": 783564, "price": "$8.99", "unit": "per lb",
              "name": "Farmhouse Delivery, Dean & Peeler Angus, 1 lb"},
             {"photo_query": "raw ground beef", "photo_id": 6018373, "price": "$10.99", "unit": "per lb",
              "name": "Mother Acres grass-fed, 1 lb"},
             {"photo_query": "raw minced beef", "photo_id": 1747907, "price": "$15.50", "unit": "per lb",
              "name": "Richardson Farms grass-fed, 1 lb"}],
          "takeaway": "Grass-fed from $10.99 to $15.50"},
         {"type": "tiers", "title": "Ground pork", "photo_query": "raw ground pork", "columns": [
             {"photo_query": "raw ground pork", "price": "$6.00", "unit": "per lb",
              "name": "Farmhouse Delivery heritage, 5 lb for $29.99"},
             {"photo_query": "minced pork raw", "price": "$10.99", "unit": "per lb",
              "name": "Shirttail Creek Farm, 1 lb"},
             {"photo_query": "ground pork bowl", "price": "$14.50", "unit": "per lb", "name": "Richardson Farms, 1 lb"}],
          "takeaway": "The 5 lb pack costs less than half per pound"},
         {"type": "cta", "title": "Want every farm price?", "body": "Comment MEAT and we'll send our free Austin meat guide."}],
     caption="Farm meat near Austin, three price tiers each, read on the farms' own sites on Dec 20, 2026.\n\n"
             "Steak (Richardson Farms): skirt $15.50/lb, boneless ribeye $35.50/lb, filet mignon $49.50/lb\n"
             "Ground beef: Farmhouse Delivery Angus $8.99, Mother Acres grass-fed $10.99, Richardson grass-fed $15.50\n"
             "Ground pork: Farmhouse Delivery heritage 5 lb $29.99 ($6.00/lb), Shirttail Creek $10.99, Richardson $14.50",
     cta="Which tier is going on your New Year's table?",
     first_comment="Sources: richardsonfarms.com, farmhousedelivery.com, motheracres.com and shirttailcreekfarm.com, "
                   "read Dec 20, 2026.",
     claims=[claim("steak", "Richardson skirt $15.50, ribeye $35.50, filet $49.50 per lb", "price", F20["rich_beef"]),
             claim("beef", "Ground beef $8.99 / $10.99 / $15.50 per lb", "price", F20["fh_beef"], F20["mother"],
                   F20["rich_beef"]),
             claim("pork", "Ground pork $6.00 / $10.99 / $14.50 per lb", "price", F20["fh_beef"], F20["shirttail_pork"],
                   F20["rich_pork"])])

# ---- Dec 28 A: New Year's lucky foods (trend pick, Instacart data)
post(id="v27-black-eyed-peas-spike", day=26, slot="A", format="reel", series="smart_tip", series_label="NEW YEAR'S",
     topic="Black-eyed peas sales jump 2,959% on Dec 31, and Texas buys 169% above the national share (Instacart)",
     hooks=[H("number", "Black-eyed peas: up 2,959% on New Year's Eve.", "Black-eyed peas: +2,959%"),
            H("local", "Texas buys way more black-eyed peas than the rest of the country.", "Texas loves black-eyed peas"),
            H("question", "Black-eyed peas on New Year's... is it a Texas thing?", "Is it a Texas thing?")],
     chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Instacart orders around New Year's"},
         {"visual": "fact", "kicker": "Dec 31", "screen": "+2,959%", "sub": "Canned black-eyed peas vs a typical day",
          "say": "So on New Year's Eve, canned black-eyed peas jump almost three thousand percent on Instacart."},
         {"visual": "fact", "kicker": "Texas", "screen": "+169%", "sub": "Above the national share",
          "say": "And Texas? We buy a hundred sixty-nine percent above the national share."},
         {"visual": "fact", "kicker": "Also up", "screen": "Collards +740%", "sub": "Canned greens +842%",
          "say": "Collards are up seven forty... canned greens eight forty-two."},
         {"visual": "cta", "screen": "Peas and greens at your house?", "sub": "Tell us your New Year's plate",
          "say": "So... black-eyed peas at your house this year?"}],
     caption="Instacart's New Year's data (orders from the end of 2025): canned black-eyed peas were up 2,959% on "
             "Dec 31 vs a typical day, collards +740%, canned greens +842%. Texas bought black-eyed peas at 169% above "
             "the national share.",
     cta="What's on your New Year's plate?",
     first_comment="Source: Instacart, New Year's lucky foods data, updated Dec 15, 2026.",
     claims=[claim("instacart", "Black-eyed peas +2,959% Dec 31; Texas +169% vs national share; collards +740%",
                   "general", FSD20["instacart"])])

# ---- Dec 29 A (Tuesday tags): breakfast at US average prices (BLS, durable)
post(id="f09-tags-us-average-breakfast", day=27, slot="A", format="reel", style="tags", series="smart_tip",
     series_label="2026 PRICES", cta_keyword="GUIDE",
     topic="Price-tag Reel: breakfast at US average prices, November 2026 ($1.66, BLS)",
     hooks=[H("number", "Breakfast at America's average prices: $1.66.", "US average breakfast: $1.66"),
            H("question", "What does breakfast cost at average US prices?", "What does breakfast cost?"),
            H("myth", "Bacon got cheaper this year. Here's the whole plate.", "Bacon got cheaper this year")],
     chosen_hook=0,
     header="Breakfast at US prices", subheader="BLS averages, November 2026",
     items=[
         {"short": "2 eggs", "cost": "$0.38", "name": "Eggs, grade A large, $2.30 a dozen", "photo_query": "eggs carton",
          "photo_id": 379406, "say": "Two eggs... thirty-eight cents."},
         {"short": "2 oz bacon", "cost": "$0.79", "name": "Bacon, sliced, $6.36 a pound",
          "photo_query": "cooked bacon strips", "photo_id": 4401891, "say": "Two ounces of bacon, seventy-nine cents."},
         {"short": "2 oz toast", "cost": "$0.23", "name": "White bread, $1.88 a pound", "photo_query": "toast bread",
          "photo_id": 6774157, "say": "Two ounces of toast, twenty-three cents."},
         {"short": "1 cup milk", "cost": "$0.26", "name": "Whole milk, $4.19 a gallon", "photo_query": "glass of milk",
          "say": "And a glass of milk... twenty-six cents."}],
     plate_query="eggs bacon toast breakfast", plate_line="The whole plate", total="$1.66",
     total_sub="at US average prices, Nov 2026", question="What does yours cost?",
     source="BLS average prices, US city average, Nov 2026 (FRED). National averages, not Austin shelf prices.",
     say_intro="Here's breakfast at America's average grocery prices...",
     say_plate="The whole plate? A dollar sixty-six. What does yours cost?",
     caption="2 eggs $0.38 + 2 oz bacon $0.79 + 2 oz white toast $0.23 + 1 cup whole milk $0.26 = $1.66.\n\nBLS "
             "US city average prices for November 2026: eggs $2.30 a dozen, sliced bacon $6.36/lb, white bread "
             "$1.88/lb, whole milk $4.19 a gallon. National averages, not Austin shelf prices.",
     cta="What does your usual breakfast cost?",
     first_comment="Source: BLS average price data via FRED (APU0000708111, APU0000704111, APU0000702111, "
                   "APU0000709112), read Dec 20, 2026.",
     claims=[claim("eggs", "US average eggs $2.301 a dozen, Nov 2026", "general", B20["eggs"]),
             claim("bacon", "US average bacon $6.359/lb, Nov 2026", "general", B20["bacon"]),
             claim("bread", "US average white bread $1.875/lb, Nov 2026", "general", B20["bread"]),
             claim("milk", "US average whole milk $4.187 a gallon, Nov 2026", "general", B20["milk"])])

# ---- Dec 31 A (Thursday just): date labels
post(id="f10-just-date-labels", day=29, slot="A", format="reel", style="just", series="label_breakdown",
     cta_keyword="GUIDE",
     topic='Label Reel: "sell by", "best if used by" and "freeze by" dates (USDA FSIS)',
     hooks=[H("myth", '"Sell by" date? That\'s just for the store.', "That's just for the STORE"),
            H("question", "Tossing food the day after the date?", "Tossing food on the date?"),
            H("number", "Three dates on your food that aren't safety dates.", "3 dates that aren't about safety")],
     chosen_hook=0,
     beats=[
         {"photo_query": "grocery shelves", "photo_id": 949913, "small": '"Sell by" date?', "big": "STORE",
          "after": "It tells the store how long to display it.", "source": "USDA FSIS food product dating", "secs": 3.4,
          "say": '"Sell by" date? That\'s just for the store. It says how long to keep it on the shelf.'},
         {"photo_query": "eggs carton", "photo_id": 379406, "small": '"Best if used by"?', "big": "FLAVOR",
          "after": "Not a purchase or safety date.", "source": "USDA FSIS food product dating", "secs": 3.0,
          "say": '"Best if used by"? That\'s about flavor. Not safety.'},
         {"photo_query": "raw ground beef", "photo_id": 783564, "small": '"Freeze by"?', "big": "QUALITY",
          "after": "Freeze it by then for peak quality.", "source": "USDA FSIS food product dating", "secs": 3.0,
          "say": '"Freeze by"? Same thing... it\'s about quality.'},
         {"bg": "field", "small": "Only one date is about safety:", "big": "FORMULA",
          "after": "Don't use infant formula after its use-by date.", "wordmark": True, "secs": 3.4,
          "say": "The one real exception? Infant formula. Don't use it after the use-by date."}],
     caption="USDA FSIS: a sell-by date tells the store how long to display a product. Best if used by is about "
             "flavor or quality, and freeze by is about peak quality. None of them are safety dates. The exception: "
             "infant formula, which you shouldn't buy or use after its use-by date.\n\nFood past its date should "
             "still be safe if handled properly until spoilage shows.",
     cta="Which date have you been tossing food over?",
     first_comment="Source: USDA FSIS, Food Product Dating (fsis.usda.gov), read Dec 20, 2026.",
     claims=[claim("dating", "Sell-by, best-if-used-by and freeze-by aren't safety dates; infant formula use-by is",
                   "definition", FSD20["dating"])])

# ---- Jan 1 A: 2026 in groceries, one stat per beat (trend pick 5)
post(id="v28-2026-in-groceries", day=30, slot="A", format="reel", series="smart_tip", series_label="2026 PRICES",
     topic="2026 in groceries: eggs and butter down 15%, coffee and milk up 3% (BLS averages)",
     hooks=[H("number", "Eggs and butter both fell 15% this year.", "Eggs and butter: down 15%"),
            H("question", "What got cheaper at the grocery store in 2026?", "What got cheaper in 2026?"),
            H("myth", "Not everything got pricier this year.", "Not everything went up")], chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "US average prices, Dec 2025 vs Nov 2026"},
         {"visual": "fact", "kicker": "Eggs", "screen": "Down 15%", "sub": "$2.71 to $2.30 a dozen",
          "say": "Eggs? Down fifteen percent this year."},
         {"visual": "fact", "kicker": "Butter", "screen": "Down 15%", "sub": "$4.41 to $3.73 a pound",
          "say": "Butter... also down fifteen."},
         {"visual": "fact", "kicker": "Bacon", "screen": "Down 6%", "sub": "$6.76 to $6.36 a pound",
          "say": "Bacon, down six."},
         {"visual": "fact", "kicker": "Milk", "screen": "Up 3%", "sub": "$4.05 to $4.19 a gallon",
          "say": "Milk went up about three percent."},
         {"visual": "fact", "kicker": "Coffee", "screen": "Up 3%", "sub": "$9.05 to $9.33 a pound",
          "say": "And coffee, up three."},
         {"visual": "cta", "screen": "Which one did you notice?", "sub": "National averages, BLS",
          "say": "Which one did you actually notice?"}],
     caption="US average prices from the Bureau of Labor Statistics, December 2025 vs November 2026:\n\nEggs $2.71 to "
             "$2.30 a dozen (down 15%)\nButter $4.41 to $3.73 a pound (down 15%)\nBacon $6.76 to $6.36 a pound (down "
             "6%)\nWhole milk $4.05 to $4.19 a gallon (up 3%)\nCoffee $9.05 to $9.33 a pound (up 3%)\n\nNational "
             "averages, not Austin shelf prices.",
     cta="What did you notice most at the store this year?",
     first_comment="Source: BLS average price data via FRED, read Dec 20, 2026.",
     claims=[claim("eggs", "Eggs $2.712 to $2.301", "general", B20["eggs"]),
             claim("butter", "Butter $4.408 to $3.727/lb", "general", B20["butter"]),
             claim("bacon", "Bacon $6.760 to $6.359/lb", "general", B20["bacon"]),
             claim("milk", "Milk $4.047 to $4.187/gal", "general", B20["milk"]),
             claim("coffee", "Coffee $9.053 to $9.329/lb", "general", B20["coffee"])])

# ---- Jan 2 A: countdown, cheapest protein saved for last (trend pick 2)
post(id="v29-countdown-cheapest-protein", day=31, slot="A", format="reel", series="smart_tip",
     series_label="2026 PRICES",
     topic="Countdown: five proteins by US average price per pound, cheapest last (BLS)",
     hooks=[H("number", "Five proteins by price per pound. Number one is $1.70.", "#1 is $1.70 a pound"),
            H("question", "What's the cheapest meat per pound in America?", "Cheapest meat per pound?"),
            H("myth", "Chicken breast isn't the cheapest chicken.", "Breast isn't the cheapest")], chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "US average price per pound, Nov 2026"},
         {"visual": "fact", "kicker": "#5", "screen": "Ground beef $6.76",
          "say": "Number five... ground beef, six seventy-six a pound."},
         {"visual": "fact", "kicker": "#4", "screen": "Bacon $6.36", "say": "Four, bacon. Six thirty-six."},
         {"visual": "fact", "kicker": "#3", "screen": "Chicken breast $4.02",
          "say": "Three, boneless chicken breast, four oh two."},
         {"visual": "fact", "kicker": "#2", "screen": "Whole chicken $2.01", "say": "Two... a whole chicken. Two oh one."},
         {"visual": "fact", "kicker": "#1", "screen": "Chicken legs $1.70", "sub": "Bone-in",
          "say": "And number one? Bone-in chicken legs. A dollar seventy."},
         {"visual": "cta", "screen": "Which one do you buy most?", "sub": "National averages, BLS",
          "say": "So which one's in your cart most?"}],
     caption="US average price per pound, November 2026 (BLS):\n\n5. Ground beef $6.76\n4. Sliced bacon $6.36\n"
             "3. Boneless chicken breast $4.02\n2. Whole chicken $2.01\n1. Bone-in chicken legs $1.70\n\nNational "
             "averages, not Austin shelf prices.",
     cta="Which one do you buy most?",
     first_comment="Source: BLS average price data via FRED, read Dec 20, 2026.",
     claims=[claim("beef", "Ground beef $6.761/lb", "general", B20["beef"]),
             claim("bacon", "Bacon $6.359/lb", "general", B20["bacon"]),
             claim("chicken", "Chicken breast $4.021, whole $2.014, legs $1.698 per lb", "general", B20["chx_breast"],
                   B20["chx_whole"], B20["chx_legs"])])

# ---- Jan 2 B (Saturday tiers): US average prices (BLS, durable)
post(id="f11-tiers-us-average-meat", day=31, slot="B", format="carousel", style="tiers", series="smart_tip",
     series_label="2026 PRICES", cta_keyword="GUIDE",
     topic="Budget, middle or splurge at US average prices: chicken and beef cuts per lb (BLS)",
     hooks=[H("number", "Chicken: $1.70 or $4.02 a pound?", "Chicken: $1.70 or $4.02?"),
            H("question", "Which cut gives you the most for your money?", "Most for your money?"),
            H("myth", "Steak costs 2x ground beef. Here's the math.", "Steak costs 2x ground beef")], chosen_hook=0,
     source="BLS average prices via FRED, Dec 20, 2026",
     slides=[
         {"type": "gen_photo", "photo": "raw-ground-beef-bacon-chicken",
          "sub": "Budget, middle or splurge? US average prices per pound"},
         {"type": "tiers", "title": "Chicken", "photo_query": "raw chicken", "columns": [
             {"photo_query": "raw chicken drumsticks", "price": "$1.70", "unit": "per lb", "name": "Chicken legs, bone-in"},
             {"photo_query": "whole raw chicken", "price": "$2.01", "unit": "per lb", "name": "Whole chicken"},
             {"photo_query": "raw chicken breast", "photo_id": 7168569, "price": "$4.02", "unit": "per lb",
              "name": "Chicken breast, boneless"}],
          "takeaway": "Legs cost less than half of breast"},
         {"type": "tiers", "title": "Beef", "photo_query": "raw beef", "columns": [
             {"photo_query": "raw ground beef", "photo_id": 783564, "price": "$6.76", "unit": "per lb",
              "name": "Ground beef, 100% beef (Nov)"},
             {"photo_query": "chuck roast raw", "price": "$9.08", "unit": "per lb",
              "name": "Chuck roast, Choice, boneless (Oct)"},
             {"photo_query": "raw sirloin steak", "price": "$13.85", "unit": "per lb",
              "name": "Sirloin steak, Choice, boneless (Oct)"}],
          "takeaway": "Sirloin is 2x ground beef per pound"},
         {"type": "cta", "title": "Want Austin prices?", "body": KEYWORD_CTA}],
     caption="Budget, middle or splurge, at US average prices from the Bureau of Labor Statistics.\n\nChicken "
             "(Nov 2026): bone-in legs $1.70/lb, whole $2.01/lb, boneless breast $4.02/lb\nBeef: ground beef $6.76/lb "
             "(Nov), Choice boneless chuck roast $9.08/lb and sirloin steak $13.85/lb (Oct, latest)\n\nNational "
             "averages, not Austin shelf prices.",
     cta="Which tier do you usually buy?",
     first_comment="Source: BLS average price data via FRED, read Dec 20, 2026.",
     claims=[claim("chicken", "Chicken legs $1.698, whole $2.014, breast $4.021 per lb", "general", B20["chx_legs"],
                   B20["chx_whole"], B20["chx_breast"]),
             claim("beef", "Ground beef $6.761 (Nov), chuck $9.083, sirloin $13.848 (Oct) per lb", "general",
                   B20["beef"], B20["chuck"], B20["sirloin"])])

# ---- Jan 3 A: butter got cheaper (one-item surprise)
post(id="v30-butter-cheaper-milk-up", day=32, slot="A", format="reel", series="smart_tip", series_label="2026 PRICES",
     topic="Butter fell 15% in 2026 while milk rose 3% (BLS averages)",
     hooks=[H("myth", "Butter got cheaper this year. Milk didn't.", "Butter got cheaper. Milk didn't."),
            H("number", "Butter: 68 cents a pound cheaper than last December.", "Butter: 68¢ cheaper"),
            H("question", "Did you notice butter got cheaper?", "Butter got cheaper?")], chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "US average prices, Dec 2025 vs Nov 2026"},
         {"visual": "bars", "screen": "Butter, a pound", "data": [
             {"label": "Dec 2025", "value": 4.41}, {"label": "Nov 2026", "value": 3.73, "hi": True}],
          "source": "BLS average price, butter, stick, US city average (FRED)",
          "say": "So butter... actually got cheaper. Four forty-one a pound last December. Three seventy-three now."},
         {"visual": "bars", "screen": "Whole milk, a gallon", "data": [
             {"label": "Dec 2025", "value": 4.05}, {"label": "Nov 2026", "value": 4.19, "hi": True}],
          "source": "BLS average price, whole milk, US city average (FRED)",
          "say": "Milk went the other way. Four oh five... to four nineteen."},
         {"visual": "cta", "screen": "Stocking up on butter?", "sub": "Tell us what you paid",
          "say": "So... are you stocking up on butter?"}],
     caption="US average prices from the Bureau of Labor Statistics:\n\nButter, stick: $4.41/lb (Dec 2025) to $3.73/lb "
             "(Nov 2026), down 15%\nWhole milk: $4.05 to $4.19 a gallon, up 3%\n\nNational averages, not Austin shelf "
             "prices.",
     cta="What did you pay for butter this week, and where?",
     first_comment="Source: BLS average price data via FRED (APU0000FS1101, APU0000709112), read Dec 20, 2026.",
     claims=[claim("butter", "Butter $4.408 to $3.727/lb", "general", B20["butter"]),
             claim("milk", "Milk $4.047 to $4.187/gal", "general", B20["milk"])])

# ---- Jan 3 B: date labels myth/fact carousel (feeds the Stories quiz)
post(id="v31-date-labels-myths", day=32, slot="B", format="carousel", series="label_breakdown",
     topic="Myth or fact: the dates on your food (USDA FSIS food product dating)",
     hooks=[H("myth", "Past the date doesn't mean toss it.", "Past the date ≠ toss it"),
            H("number", "4 dates on your food, 1 about safety.", "4 dates, 1 about safety"),
            H("question", "Do you toss food on the date?", "Toss food on the date?")], chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "gen_photo", "photo": "eggs-bacon-grits-plate", "sub": "Myth or fact: the dates on your food"},
         {"type": "myth_fact", "myth": "Past the sell-by date means toss it",
          "fact": "Sell-by tells the store how long to display it. It isn't a safety date.",
          "myth_query": "grocery store aisle", "fact_query": "refrigerator food", "source": "USDA FSIS, Food Product Dating"},
         {"type": "myth_fact", "myth": "Best if used by is a safety deadline",
          "fact": "It's about flavor or quality. Not a purchase or safety date.",
          "myth_query": "food label date", "fact_query": "kitchen pantry", "source": "USDA FSIS, Food Product Dating"},
         {"type": "myth_fact", "myth": "Federal law requires dates on food",
          "fact": "Only infant formula. Other product dating isn't federally required.",
          "myth_query": "grocery shopping", "fact_query": "baby bottle", "source": "USDA FSIS, Food Product Dating"},
         {"type": "text", "title": "Past the date?",
          "body": "FSIS: it should still be safe if handled properly until spoilage shows. Don't use infant formula "
                  "after its use-by date.", "source": "USDA FSIS, Food Product Dating"},
         {"type": "cta", "title": "Which one surprised you?", "body": KEYWORD_CTA}],
     caption="USDA FSIS on the dates on your food:\n\nSell-by: for the store's display, not a safety date.\nBest if "
             "used by: flavor or quality, not a safety date.\nFederal law requires dates only on infant formula.\n\n"
             "Past the date, food should still be safe if handled properly until spoilage shows. Infant formula is "
             "the exception: don't use it after its use-by date.",
     cta=KEYWORD_CTA,
     first_comment="Source: USDA FSIS, Food Product Dating, read Dec 20, 2026.",
     claims=[claim("dating", "Date label meanings and the infant formula exception", "definition", FSD20["dating"])])

# ---- TikTok slot C, Dec 28 - Jan 3 (photo carousels)
safety_c13("c26-sell-by-store", 26, "What a sell-by date really means",
           [("myth", "The sell-by date isn't for you.", "Sell-by isn't for you"),
            ("question", "Tossing milk on the sell-by date?", "Tossing it on the sell-by date?"),
            ("number", "Sell-by: one date, zero safety meaning.", "Sell-by isn't a safety date")],
           [("Sell-by", "It's for the store", "Sell-by tells the store how long to display it."),
            ("Safety?", "Not a safety date", "USDA says it isn't a safety date."),
            ("At home", "Handled right, it's fine", "Handled properly, it's still safe until it actually spoils.")],
           "USDA FSIS: a sell-by date tells the store how long to display a product; it is not a safety date.",
           "Sell-by is for the store", FSD20["dating"])
safety_c13("c27-infant-formula-date", 27, "The one food date that is about safety",
           [("number", "Only one date on food is federally required.", "Only 1 date is required"),
            ("question", "Which date on food actually matters for safety?", "Which date matters?"),
            ("warning", "Never use infant formula past its use-by date.", "Formula past use-by: no")],
           [("Federal rule", "Only infant formula", "Federal rules only require dates on infant formula."),
            ("Use-by", "Don't buy or use it after", "Don't buy or use formula after its use-by date."),
            ("Everything else", "Quality dates", "On everything else, the dates are about quality.")],
           "USDA FSIS: except for infant formula, product dating isn't required by federal regulations; don't buy or "
           "use baby formula after its use-by date.", "Infant formula use-by exception", FSD20["dating"])
safety_c13("c28-opened-hot-dogs-deli", 28, "Opened hot dogs and deli meat: how long they last",
           [("number", "Opened deli meat: 3 to 5 days.", "Opened deli meat: 3-5 days"),
            ("question", "How long is opened lunch meat good?", "How long is opened lunch meat good?"),
            ("warning", "Deli meat doesn't last as long as hot dogs.", "Deli meat goes first")],
           [("Deli meat, opened", "3 to 5 days", "Opened or deli-sliced lunch meat keeps three to five days."),
            ("Hot dogs, opened", "1 week", "Opened hot dogs, one week."),
            ("Unopened", "2 weeks", "Unopened packs of either, two weeks.")],
           "FoodSafety.gov: opened or deli-sliced luncheon meat 3 to 5 days, opened hot dogs 1 week, unopened 2 weeks.",
           "Hot dog and lunch meat fridge times", FSD20["cold"])
safety_c13("c29-soups-stews", 29, "New Year's soup and stew: fridge and freezer times",
           [("number", "Soup and stew: 3 to 4 days in the fridge.", "Soup: 3-4 days"),
            ("question", "Making a big pot of black-eyed peas?", "Big pot of peas?"),
            ("local", "Freeze the extra New Year's soup.", "Freeze the extra soup")],
           [("Fridge", "3 to 4 days", "Soups and stews keep three to four days in the fridge."),
            ("Freezer", "2 to 3 months", "Freeze them and they're best within two to three months."),
            ("Reheat", "Bring to a boil", "Reheat soup to a rolling boil.")],
           "FoodSafety.gov: soups and stews 3 to 4 days in the fridge, 2 to 3 months frozen. USDA FSIS: bring soups "
           "to a rolling boil when reheating.", "Soup and stew storage", FSD20["cold"])
safety_c13("c30-ground-vs-steak", 30, "Raw ground meat vs steak: how long in the fridge",
           [("number", "Ground beef: 1 to 2 days. Steak: 3 to 5.", "Ground: 1-2 days. Steak: 3-5"),
            ("question", "Why does ground beef go bad faster than steak?", "Ground beef goes first"),
            ("warning", "Not cooking it in 2 days? Freeze it.", "Freeze it by day 2")],
           [("Ground meat", "1 to 2 days", "Raw ground meat keeps one to two days in the fridge."),
            ("Steaks, chops, roasts", "3 to 5 days", "Steaks, chops and roasts, three to five days."),
            ("Freezer", "3 to 4 months vs 4 to 12", "Frozen: ground meat three to four months, steaks up to a year.")],
           "FoodSafety.gov: raw ground meats 1 to 2 days fridge, 3 to 4 months freezer; steaks, chops and roasts 3 to "
           "5 days, 4 to 12 months.", "Ground meat vs steak storage", FSD20["cold"])
safety_c13("c31-chicken-freezer-year", 31, "A whole raw chicken keeps a year in the freezer",
           [("number", "A whole frozen chicken is good for a year.", "Frozen chicken: 1 year"),
            ("question", "How long can chicken stay in the freezer?", "How long in the freezer?"),
            ("myth", "Freezer chicken doesn't go bad at 0°F.", "0°F keeps it safe")],
           [("Whole chicken", "1 year", "A whole raw chicken keeps a year in the freezer."),
            ("Pieces", "9 months", "Pieces, nine months."),
            ("Fridge", "1 to 2 days", "Raw chicken in the fridge? One to two days.")],
           "FoodSafety.gov: raw whole chicken or turkey 1 to 2 days fridge, 1 year frozen; pieces 9 months. Food kept "
           "at 0°F can be kept indefinitely; freezer times are for quality.", "Chicken storage times", FSD20["cold"])
safety_c13("c32-salads-dont-freeze", 32, "Egg, chicken and tuna salad: 3 to 4 days, don't freeze",
           [("number", "Chicken salad: 3 to 4 days.", "Chicken salad: 3-4 days"),
            ("warning", "Don't freeze egg or tuna salad.", "Don't freeze tuna salad"),
            ("question", "How long does homemade chicken salad last?", "How long does it last?")],
           [("Fridge", "3 to 4 days", "Egg, chicken, tuna and macaroni salads keep three to four days."),
            ("Freezer", "Doesn't freeze well", "And they don't freeze well."),
            ("Tip", "Make what you'll eat", "So make what you'll eat in a few days.")],
           "FoodSafety.gov: egg, chicken, ham, tuna and macaroni salads 3 to 4 days in the fridge; they don't freeze well.",
           "Deli salads storage", FSD20["cold"])

# ---- Moves (Dec 20)
_MOVES20 = {"f01-tags-heb-breakfast": 38, "d10a-farm-veg-sweet-potato": 39, "v04-wtf-organic-eggs": 40,
            "d11a-sale-tag": 41, "v15-swap-coffee-creamer": 42, "d19b-texas-warning-labels": 43, "f03-tiers-heb-breakfast": 44}
for _p in POSTS:
    if _p["id"] in _MOVES20:
        _p["day"] = _MOVES20[_p["id"]]

# ---- Moves (Dec 27 performance review): price-change Reel up (v24 and x25 beat the Instagram median), v03 and v29 back
_MOVES27 = {"v30-butter-cheaper-milk-up": 28, "v03-four-label-myths": 31, "v29-countdown-cheapest-protein": 32}
for _p in POSTS:
    if _p["id"] in _MOVES27:
        _p["day"] = _MOVES27[_p["id"]]


# =========================================================== WEEKLY RUN DEC 27 (Sunday content run)
# The device browser was offline a third Sunday: no store-site prices, and farm prices read today would be over 7 days
# old by Jan 4-10. Tags/tiers use BLS national averages via FRED (labelled national, not Austin shelf prices).
# Trend picks used: grocery spend ladder (USDA food plans), one mover one number (tomatoes), fiber countdown best last.
D27 = "2026-12-27"


def fred27(series, title, values):
    return src("https://fred.stlouisfed.org/data/" + series + ".txt", "government_data",
               "BLS average price via FRED, " + title + ", US city average (read " + D27 + "): " + values, D27)


B27 = {
    "tomatoes": fred27("APU0000712311", "tomatoes, field grown, per lb", "Dec 2025 1.840; Sep 2026 1.992; Oct 2026 2.084; Nov 2026 2.532"),
    "beans": fred27("APU0000714233", "beans, dried, any type, per lb", "Dec 2025 1.689; Nov 2026 1.615"),
    "beef": fred27("APU0000703112", "ground beef, 100% beef, per lb", "Dec 2025 6.687; Nov 2026 6.761"),
    "cheddar": fred27("APU0000710212", "cheddar cheese, natural, per lb", "Dec 2025 5.789; Nov 2026 5.783"),
    "bananas": fred27("APU0000711211", "bananas, per lb", "Dec 2025 0.656; Nov 2026 0.645"),
    "oranges": fred27("APU0000711311", "oranges, navel, per lb", "Dec 2025 1.570; Sep 2026 1.723 (latest)"),
    "eggs": fred27("APU0000708111", "eggs, grade A large, per dozen", "Dec 2025 2.712; Nov 2026 2.301"),
    "potatoes": fred27("APU0000712112", "potatoes, white, per lb", "Dec 2025 0.847; Nov 2026 0.957"),
    "rice": fred27("APU0000701312", "rice, white, long grain, uncooked, per lb", "Dec 2025 1.076; Nov 2026 1.115"),
}
S27 = {
    "food_plans": src("https://www.fna.usda.gov/research/cnpp/usda-food-plans/cost-food-monthly-reports",
                      "government_data",
                      "USDA Cost of Food, November 2026 (page updated Dec 16, 2026, read " + D27 + "), weekly cost per person, "
                      "ages 20-50: Thrifty female $58.80, male $73.90; Low-Cost female $64.10, male $73.70; Moderate-Cost "
                      "female $78.20, male $92.40; Liberal female $99.90, male $112.90. Footnote: costs are for individuals "
                      "in 4-person households; 2-person households add 10% after summing. Couple with +10%: Thrifty $145.97, "
                      "Low-Cost $151.58, Moderate $187.66, Liberal $234.08 a week. Thrifty reference family of four: "
                      "$237.10 a week, $1,027.60 a month.", D27),
    "organic": src("https://www.ams.usda.gov/rules-regulations/organic/labeling", "standard",
                   "USDA AMS organic labeling (read " + D27 + "): '100 percent organic' = 100% organic ingredients "
                   "(excluding salt and water); 'organic' = at least 95% organic ingredients; both may show the USDA "
                   "organic seal. 'Made with organic ___' = at least 70% organic ingredients; must not show the USDA seal "
                   "anywhere. Under 70%: may list organic ingredients but no seal and no 'organic' on the main panel.", D27),
    "fiber": src("https://www.dietaryguidelines.gov/resources/2020-2025-dietary-guidelines-online-materials/food-sources-select-nutrients/food-0",
                 "standard",
                 "Food Sources of Dietary Fiber, grams per standard portion (read " + D27 + "): navy beans 1/2 cup 9.6; "
                 "lentils 1/2 cup 7.8; pinto beans 1/2 cup 7.7; black beans 1/2 cup 7.5; chickpeas 1/2 cup 6.3; kidney "
                 "beans 1/2 cup 5.7; white beans 1/2 cup 5.7; black-eyed peas 1/2 cup 5.6; green peas 1 cup 8.8; canned "
                 "pumpkin 1 cup 7.1; Brussels sprouts 1 cup 6.4; sweet potato 1 cup 6.3; winter squash 1 cup 5.7; broccoli "
                 "cooked 1 cup 5.2; collard greens 1 cup 4.8; spinach cooked 1 cup 4.3; baked potato with skin 1 medium "
                 "3.9; mushrooms cooked 1 cup 3.4; red bell pepper raw 1 cup 3.1; turnip cooked 1 cup 3.1; onions cooked "
                 "1 cup 2.9; beets cooked 1 cup 2.8; raspberries 1 cup 8.0; blackberries 1 cup 7.6; pear 1 medium 5.5; "
                 "kiwifruit 1 cup 5.4; grapefruit 1 fruit 5.0; avocado 1/2 cup 5.0; orange 1 medium 3.7; banana 1 medium "
                 "3.2; strawberries 1 cup 3.0; pumpkin seeds 1 oz 5.2; almonds 1 oz 3.5.", D27),
    "cold": src("https://www.foodsafety.gov/food-safety-charts/cold-food-storage-charts", "standard",
                "Cold food storage chart (read " + D27 + "), fridge / freezer: raw eggs in shell 3-5 weeks / don't freeze "
                "in shell; hard-cooked eggs 1 week / don't freeze; bacon 1 week / 1 month; raw sausage 1-2 days / 1-2 "
                "months; pizza 3-4 days / 1-2 months; cooked meat or poultry leftovers 3-4 days / 2-6 months; whole "
                "chicken or turkey 1-2 days / 1 year; poultry pieces 1-2 days / 9 months; steaks, chops, roasts 3-5 days / "
                "4-12 months; ground meats 1-2 days / 3-4 months; hot dogs opened 1 week / 1-2 months; luncheon meat "
                "opened or deli sliced 3-5 days / 1-2 months. Freezer times are for quality; food kept at 0°F can be kept "
                "indefinitely.", D27),
    "temps": src("https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures", "standard",
                 "Safe minimum internal temperatures (read " + D27 + "): ground beef and pork 160°F; beef, pork, veal, lamb "
                 "steaks, chops, roasts 145°F with a 3-minute rest; all poultry 165°F; egg dishes 160°F; leftovers and "
                 "casseroles 165°F; fish 145°F.", D27),
    "leftovers": src("https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/leftovers-and-food-safety",
                     "standard",
                     "FSIS Leftovers and Food Safety (read " + D27 + "): refrigerate leftovers within 2 hours; discard "
                     "perishables left out more than 2 hours, or 1 hour above 90°F; leftovers keep 3 to 4 days in the "
                     "fridge or 3 to 4 months frozen; frozen leftovers are safe indefinitely but lose moisture and flavor; "
                     "reheat to 165°F; bring sauces, soups and gravies to a rolling boil.", D27),
}
SRC27 = "Sources: USDA FSIS and FoodSafety.gov, checked Dec 27, 2026."
NAT27 = "National averages, not Austin shelf prices."

# ---- v29 (Jan 3): trend scout, don't give away #1 in the hook
for _p in POSTS:
    if _p["id"] == "v29-countdown-cheapest-protein":
        _p["chosen_hook"] = 1

# ---- Jan 4 A: grocery spend ladder (trend pick 1)
post(id="v32-grocery-budget-ladder", day=33, slot="A", format="reel", series="smart_tip", series_label="2027 BUDGET",
     topic="Grocery spend ladder: USDA's four weekly food budgets for two adults, November 2026",
     hooks=[H("question", "Two adults, one week of groceries. USDA has four budgets... which one are you?",
              "Which grocery budget are you?"),
            H("number", "USDA says two adults spend $146 to $234 a week on food.", "$146 to $234 a week"),
            H("myth", "There's no one normal grocery bill. USDA has four.", "USDA has 4 grocery budgets")],
     chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "USDA food plans, two adults 20-50, Nov 2026"},
         {"visual": "bars", "screen": "A week of groceries for two", "data": [
             {"label": "Thrifty", "value": 146}, {"label": "Low-cost", "value": 152},
             {"label": "Moderate", "value": 188}, {"label": "Liberal", "value": 234, "hi": True}],
          "source": "USDA Cost of Food, November 2026",
          "say": "So USDA prices out four grocery budgets. For two adults... thrifty is about one forty-six a week. "
                 "Low-cost, one fifty-two. Moderate, one eighty-eight. And liberal? Two thirty-four."},
         {"visual": "fact", "kicker": "Family of four", "screen": "$237 a week", "sub": "Thrifty plan, two kids 6-11",
          "say": "A family of four on the thrifty plan? Two thirty-seven a week."},
         {"visual": "cta", "screen": "Which one are you?", "sub": "National USDA figures",
          "say": "So... which one are you?"}],
     caption="USDA's four food plans, November 2026, for two adults aged 20 to 50 (USDA's +10% for a two-person "
             "household):\n\nThrifty: about $146 a week\nLow-cost: about $152\nModerate: about $188\nLiberal: about $234"
             "\n\nThrifty plan for a family of four (two kids, 6 to 11): $237.10 a week. National figures.",
     cta="Which one are you? Tell us in the comments.",
     first_comment="Source: USDA Food and Nutrition Service, Cost of Food monthly reports, November 2026, read Dec 27, 2026.",
     claims=[claim("plans", "Couple weekly: thrifty $145.97, low-cost $151.58, moderate $187.66, liberal $234.08; "
                   "thrifty family of four $237.10", "general", S27["food_plans"])])

# ---- Jan 5 A (Tuesday tags): chili night at US average prices
post(id="f12-tags-us-average-chili", day=34, slot="A", format="reel", style="tags", series="smart_tip",
     series_label="2027 BUDGET", cta_keyword="GUIDE",
     topic="Price-tag Reel: chili for four at US average prices, November 2026 ($12.36, BLS)",
     hooks=[H("number", "Chili for four at America's average prices: $12.36.", "Chili for 4: $12.36"),
            H("question", "What does a pot of chili cost at average US prices?", "What does chili cost?"),
            H("myth", "Tomatoes went up 38%. Chili still costs about $3 a bowl.", "Chili: about $3 a bowl")],
     chosen_hook=0,
     header="Chili at US prices", subheader="BLS averages, November 2026",
     items=[
         {"short": "1 lb ground beef", "cost": "$6.76", "name": "Ground beef, 100% beef, $6.76 a pound",
          "photo_query": "raw ground beef", "photo_id": 783564, "say": "A pound of ground beef... six seventy-six."},
         {"short": "1 lb dried beans", "cost": "$1.62", "name": "Dried beans, $1.62 a pound",
          "gen": "dried-pinto-beans", "say": "A pound of dried beans, a dollar sixty-two."},
         {"short": "1 lb tomatoes", "cost": "$2.53", "name": "Field-grown tomatoes, $2.53 a pound",
          "photo_query": "fresh tomatoes", "say": "A pound of tomatoes, two fifty-three."},
         {"short": "4 oz cheddar", "cost": "$1.45", "name": "Cheddar, $5.78 a pound",
          "gen": "cheddar-block", "say": "And four ounces of cheddar... a dollar forty-five."}],
     plate_query="bowl of chili", plate_line="Chili for four", total="$12.36",
     total_sub="$3.09 a bowl, at US average prices", question="What does yours cost?",
     source="BLS average prices, US city average, Nov 2026 (FRED). " + NAT27,
     say_intro="Here's a pot of chili for four at America's average grocery prices...",
     say_plate="Twelve thirty-six. About three bucks a bowl. What does yours cost?",
     caption="1 lb ground beef $6.76 + 1 lb dried beans $1.62 + 1 lb tomatoes $2.53 + 4 oz cheddar $1.45 = $12.36 for "
             "four, $3.09 a bowl.\n\nBLS US city average prices for November 2026: ground beef $6.76/lb, dried beans "
             "$1.62/lb, field-grown tomatoes $2.53/lb, cheddar $5.78/lb. Spices and onions not included. " + NAT27,
     cta="What goes in your chili?",
     first_comment="Source: BLS average price data via FRED (APU0000703112, APU0000714233, APU0000712311, "
                   "APU0000710212), read Dec 27, 2026.",
     claims=[claim("beef", "US average ground beef $6.761/lb, Nov 2026", "general", B27["beef"]),
             claim("beans", "US average dried beans $1.615/lb, Nov 2026", "general", B27["beans"]),
             claim("tomatoes", "US average tomatoes $2.532/lb, Nov 2026", "general", B27["tomatoes"]),
             claim("cheddar", "US average cheddar $5.783/lb, Nov 2026", "general", B27["cheddar"])])

# ---- Jan 6 A: one mover, one number (trend pick 2)
post(id="v33-tomatoes-up-38", day=35, slot="A", format="reel", series="smart_tip", series_label="2027 BUDGET",
     topic="Tomatoes went up 38% in a year while eggs fell 15% (BLS averages)",
     hooks=[H("number", "Eggs got cheaper. Tomatoes went up 38%.", "Tomatoes: up 38%"),
            H("question", "What got way more expensive this year?", "What went up the most?"),
            H("myth", "Not every price went down with eggs.", "Not everything got cheaper")], chosen_hook=0,
     beats=[
         {"visual": "bars", "screen": "Tomatoes, a pound", "data": [
             {"label": "Dec 2025", "value": 1.84}, {"label": "Nov 2026", "value": 2.53, "hi": True}],
          "source": "BLS average price, tomatoes, field grown, US city average (FRED)",
          "say": "Tomatoes went up thirty-eight percent. A dollar eighty-four a pound... now two fifty-three."},
         {"visual": "bars", "screen": "Eggs, a dozen", "data": [
             {"label": "Dec 2025", "value": 2.71}, {"label": "Nov 2026", "value": 2.30, "hi": True}],
          "source": "BLS average price, eggs, grade A large, US city average (FRED)",
          "say": "Eggs went the other way. Down fifteen."},
         {"visual": "cta", "screen": "Noticed tomatoes?", "sub": "National averages, BLS",
          "say": "Did you notice?"}],
     caption="US average prices from the Bureau of Labor Statistics:\n\nField-grown tomatoes: $1.84/lb (Dec 2025) to "
             "$2.53/lb (Nov 2026), up 38%\nEggs, grade A large: $2.71 to $2.30 a dozen, down 15%\n\n" + NAT27,
     cta="What did you pay for tomatoes this week, and where?",
     first_comment="Source: BLS average price data via FRED (APU0000712311, APU0000708111), read Dec 27, 2026.",
     claims=[claim("tomatoes", "Tomatoes $1.840 to $2.532/lb", "general", B27["tomatoes"]),
             claim("eggs", "Eggs $2.712 to $2.301", "general", B27["eggs"])])

# ---- Jan 7 A (Thursday just): organic label tiers
post(id="f13-just-organic-labels", day=36, slot="A", format="reel", style="just", series="label_breakdown",
     cta_keyword="GUIDE",
     topic='Label Reel: "100% organic", "organic" and "made with organic" (USDA AMS)',
     hooks=[H("myth", '"Organic" on the label? It can be 95%.', "Organic can mean 95%"),
            H("question", '"Made with organic"... is that organic?', '"Made with organic" = organic?'),
            H("number", "Three organic labels, three different percentages.", "3 organic labels, 3 numbers")],
     chosen_hook=0,
     beats=[
         {"photo_query": "grocery shelves", "photo_id": 949913, "small": '"100% organic"?', "big": "100%",
          "after": "Every ingredient, not counting salt and water.", "source": "USDA AMS organic labeling", "secs": 3.2,
          "say": '"One hundred percent organic"? Every ingredient. Except salt and water.'},
         {"photo_query": "eggs carton", "photo_id": 379406, "small": 'Just "organic"?', "big": "95%",
          "after": "At least 95% organic ingredients.", "source": "USDA AMS organic labeling", "secs": 3.0,
          "say": 'Just "organic"? At least ninety-five percent.'},
         {"photo_query": "grocery shelves", "photo_id": 949913, "small": '"Made with organic"?', "big": "70%",
          "after": "At least 70%. No USDA seal allowed.", "source": "USDA AMS organic labeling", "secs": 3.2,
          "say": '"Made with organic"? Seventy percent. And it can\'t use the USDA seal.'},
         {"bg": "field", "small": "Look for the seal:", "big": "95%+",
          "after": "Only the top two labels can show it.", "wordmark": True, "secs": 3.2,
          "say": "So the seal? Only shows up on the top two."}],
     caption="USDA AMS organic labels:\n\n100% organic: every ingredient organic (salt and water don't count)\n"
             "Organic: at least 95% organic ingredients\nMade with organic ___: at least 70%, and no USDA organic seal "
             "anywhere on the package\n\nOnly the first two can carry the USDA organic seal.",
     cta="Did you know organic could mean 95%?",
     first_comment="Source: USDA AMS, Labeling Organic Products (ams.usda.gov), read Dec 27, 2026.",
     claims=[claim("organic", "100% organic, organic (95%+), made with organic (70%+, no seal)", "definition",
                   S27["organic"])])

# ---- Jan 8 A: fiber countdown, best saved for last (trend pick 3)
post(id="v34-fiber-countdown", day=37, slot="A", format="reel", series="smart_tip", series_label="2027 BUDGET",
     topic="Countdown: five groceries by grams of fiber per serving, most last (DietaryGuidelines.gov)",
     hooks=[H("number", "Five groceries ranked by fiber. Number one is a pantry staple.", "#1 is a pantry staple"),
            H("question", "Which grocery has the most fiber per serving?", "Most fiber per serving?"),
            H("myth", "Most of the fiber in your cart isn't in the bread aisle.", "It's not the bread aisle")],
     chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "Grams of fiber per serving"},
         {"visual": "fact", "kicker": "#5", "screen": "Broccoli 5.2 g", "sub": "1 cup, cooked",
          "say": "Number five... a cup of cooked broccoli. Five point two grams."},
         {"visual": "fact", "kicker": "#4", "screen": "Black beans 7.5 g", "sub": "1/2 cup, cooked",
          "say": "Four, black beans. Seven and a half, in half a cup."},
         {"visual": "fact", "kicker": "#3", "screen": "Lentils 7.8 g", "sub": "1/2 cup, cooked",
          "say": "Three, lentils. Seven point eight."},
         {"visual": "fact", "kicker": "#2", "screen": "Raspberries 8 g", "sub": "1 cup",
          "say": "Two... a cup of raspberries. Eight grams."},
         {"visual": "fact", "kicker": "#1", "screen": "Navy beans 9.6 g", "sub": "1/2 cup, cooked",
          "say": "And number one? Navy beans. Nine point six grams in half a cup."},
         {"visual": "cta", "screen": "Which one's in your cart?", "sub": "DietaryGuidelines.gov fiber table",
          "say": "So... which one's already in your cart?"}],
     caption="Grams of fiber per standard serving, from the Dietary Guidelines food-source table:\n\n5. Broccoli, cooked, "
             "1 cup: 5.2 g\n4. Black beans, cooked, 1/2 cup: 7.5 g\n3. Lentils, cooked, 1/2 cup: 7.8 g\n2. Raspberries, 1 "
             "cup: 8.0 g\n1. Navy beans, cooked, 1/2 cup: 9.6 g",
     cta="Which one do you buy most?",
     first_comment="Source: DietaryGuidelines.gov, Food Sources of Dietary Fiber, read Dec 27, 2026.",
     claims=[claim("fiber", "Fiber per serving: broccoli 5.2, black beans 7.5, lentils 7.8, raspberries 8.0, navy beans 9.6",
                   "general", S27["fiber"])])

# ---- Jan 9 A: two more movers
post(id="v35-potatoes-up-beans-down", day=38, slot="A", format="reel", series="smart_tip", series_label="2027 BUDGET",
     topic="Potatoes rose 13% in a year while dried beans fell 4% (BLS averages)",
     hooks=[H("number", "Potatoes went up 13%. Dried beans got cheaper.", "Potatoes: up 13%"),
            H("question", "Which pantry staple got cheaper this year?", "What got cheaper?"),
            H("myth", "The cheapest staples didn't all go up.", "Not every staple went up")], chosen_hook=0,
     beats=[
         {"visual": "bars", "screen": "Potatoes, a pound", "data": [
             {"label": "Dec 2025", "value": 0.85}, {"label": "Nov 2026", "value": 0.96, "hi": True}],
          "source": "BLS average price, potatoes, white, US city average (FRED)",
          "say": "Potatoes went up thirteen percent. Eighty-five cents a pound... now ninety-six."},
         {"visual": "bars", "screen": "Dried beans, a pound", "data": [
             {"label": "Dec 2025", "value": 1.69}, {"label": "Nov 2026", "value": 1.62, "hi": True}],
          "source": "BLS average price, beans, dried, US city average (FRED)",
          "say": "Dried beans? Down four. A sixty-nine to a sixty-two."},
         {"visual": "cta", "screen": "Potatoes or beans this week?", "sub": "National averages, BLS",
          "say": "So... potatoes or beans this week?"}],
     caption="US average prices from the Bureau of Labor Statistics:\n\nWhite potatoes: $0.85/lb (Dec 2025) to $0.96/lb "
             "(Nov 2026), up 13%\nDried beans: $1.69 to $1.62 a pound, down 4%\n\n" + NAT27,
     cta="Which staple got pricier at your store?",
     first_comment="Source: BLS average price data via FRED (APU0000712112, APU0000714233), read Dec 27, 2026.",
     claims=[claim("potatoes", "Potatoes $0.847 to $0.957/lb", "general", B27["potatoes"]),
             claim("beans", "Dried beans $1.689 to $1.615/lb", "general", B27["beans"])])

# ---- Jan 10 A: leftovers rules
post(id="v36-leftovers-rules", day=39, slot="A", format="reel", series="smart_tip", series_label="FOOD SAFETY",
     topic="Leftovers: refrigerate within 2 hours, eat in 3 to 4 days, reheat to 165°F (USDA FSIS)",
     hooks=[H("number", "Leftovers get 2 hours on the counter. Then 4 days.", "2 hours, then 4 days"),
            H("question", "How long are leftovers really good?", "How long are leftovers good?"),
            H("myth", "Letting food cool on the counter first? Not past 2 hours.", "Don't wait to refrigerate")],
     chosen_hook=0,
     beats=[
         {"visual": "title", "say": "", "screen": "", "sub": "USDA FSIS leftovers rules"},
         {"visual": "fact", "kicker": "Counter", "screen": "2 hours", "sub": "1 hour above 90°F",
          "say": "Leftovers get two hours out. One hour if it's over ninety."},
         {"visual": "fact", "kicker": "Fridge", "screen": "3 to 4 days", "sub": "Or freeze them",
          "say": "In the fridge? Three to four days."},
         {"visual": "fact", "kicker": "Reheat", "screen": "165°F", "sub": "Soups and gravy: rolling boil",
          "say": "And reheat to one sixty-five. Soups and gravy, a rolling boil."},
         {"visual": "cta", "screen": "Send this to your leftover person", "sub": "USDA FSIS",
          "say": "Send this to whoever keeps leftovers too long."}],
     caption="USDA FSIS on leftovers: refrigerate within 2 hours (1 hour if it's above 90°F). Leftovers keep 3 to 4 days "
             "in the fridge or 3 to 4 months frozen for best quality. Reheat to 165°F, and bring soups and gravies to a "
             "rolling boil.",
     cta="What's the oldest leftover in your fridge right now?",
     first_comment="Source: USDA FSIS, Leftovers and Food Safety, read Dec 27, 2026.",
     claims=[claim("leftovers", "2-hour rule, 3-4 days, reheat to 165F", "definition", S27["leftovers"])])

# ---- Jan 6 B: leftovers myth/fact (feeds the Stories quiz)
post(id="v37-leftovers-myths", day=35, slot="B", format="carousel", series="smart_tip", series_label="FOOD SAFETY",
     topic="Myth or fact: leftovers (USDA FSIS)",
     hooks=[H("myth", "Leftovers don't last a week.", "Leftovers don't last a week"),
            H("question", "Do you let food cool before the fridge?", "Cool it first?"),
            H("number", "3 leftover myths, 1 number to remember: 165°F.", "3 leftover myths")], chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "gen_photo", "photo": "holiday-ham-dinner", "sub": "Myth or fact: leftovers"},
         {"type": "myth_fact", "myth": "Leftovers are good for a week",
          "fact": "3 to 4 days in the fridge. Freeze them for longer.",
          "myth_query": "refrigerator food", "fact_query": "food storage containers", "source": "USDA FSIS, Leftovers and Food Safety"},
         {"type": "myth_fact", "myth": "Let food cool on the counter first",
          "fact": "Refrigerate within 2 hours. 1 hour above 90°F.",
          "myth_query": "kitchen counter food", "fact_query": "refrigerator", "source": "USDA FSIS, Leftovers and Food Safety"},
         {"type": "myth_fact", "myth": "Frozen leftovers go bad",
          "fact": "They're safe indefinitely. They lose moisture and flavor over time.",
          "myth_query": "freezer food", "fact_query": "frozen food containers", "source": "USDA FSIS, Leftovers and Food Safety"},
         {"type": "text", "title": "Reheating?",
          "body": "Bring leftovers to 165°F. Bring soups, sauces and gravy to a rolling boil.",
          "source": "USDA FSIS, Leftovers and Food Safety"},
         {"type": "cta", "title": "Which one surprised you?", "body": KEYWORD_CTA}],
     caption="USDA FSIS on leftovers:\n\nFridge: 3 to 4 days. Freezer: 3 to 4 months for best quality.\nRefrigerate "
             "within 2 hours, or 1 hour above 90°F.\nFrozen leftovers stay safe indefinitely but lose moisture and "
             "flavor.\nReheat to 165°F; soups and gravies to a rolling boil.",
     cta=KEYWORD_CTA,
     first_comment="Source: USDA FSIS, Leftovers and Food Safety, read Dec 27, 2026.",
     claims=[claim("leftovers", "Leftover times, 2-hour rule, freezing, reheating", "definition", S27["leftovers"])])

# ---- Jan 7 B: what changed in a year, pantry and produce (BLS)
post(id="v38-staples-up-down", day=36, slot="B", format="carousel", series="smart_tip", series_label="2027 BUDGET",
     topic="Up or down since last December: tomatoes, potatoes, rice, beef, cheddar, bananas, dried beans, eggs (BLS)",
     hooks=[H("number", "Tomatoes up 38%. Eggs down 15%.", "Tomatoes +38%, eggs -15%"),
            H("question", "What went up at the grocery store this year?", "What went up this year?"),
            H("myth", "Cheddar didn't move at all this year.", "Cheddar didn't move")], chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "gen_photo", "photo": "oats-rice-carrots-spread", "sub": "Up or down since last December?"},
         {"type": "text", "title": "Went up",
          "body": "Tomatoes +38% ($1.84 to $2.53/lb)\nPotatoes +13% ($0.85 to $0.96/lb)\nRice +4% ($1.08 to $1.12/lb)\n"
                  "Ground beef +1% ($6.69 to $6.76/lb)",
          "source": "BLS average prices, Dec 2025 vs Nov 2026"},
         {"type": "text", "title": "Flat or down",
          "body": "Cheddar 0% ($5.79 to $5.78/lb)\nBananas -2% ($0.66 to $0.65/lb)\nDried beans -4% ($1.69 to $1.62/lb)\n"
                  "Eggs -15% ($2.71 to $2.30/dozen)",
          "source": "BLS average prices, Dec 2025 vs Nov 2026"},
         {"type": "cta", "title": "What should we track next?", "body": KEYWORD_CTA}],
     caption="US average prices from the Bureau of Labor Statistics, December 2025 vs November 2026:\n\nUp: tomatoes +38%, "
             "potatoes +13%, white rice +4%, ground beef +1%\nFlat or down: cheddar 0%, bananas -2%, dried beans -4%, "
             "eggs -15%\n\n" + NAT27,
     cta="Save this for your next grocery list.",
     first_comment="Source: BLS average price data via FRED, read Dec 27, 2026.",
     claims=[claim("tomatoes", "Tomatoes $1.840 to $2.532/lb", "general", B27["tomatoes"]),
             claim("potatoes", "Potatoes $0.847 to $0.957/lb", "general", B27["potatoes"]),
             claim("rice", "Rice $1.076 to $1.115/lb", "general", B27["rice"]),
             claim("beef", "Ground beef $6.687 to $6.761/lb", "general", B27["beef"]),
             claim("cheddar", "Cheddar $5.789 to $5.783/lb", "general", B27["cheddar"]),
             claim("bananas", "Bananas $0.656 to $0.645/lb", "general", B27["bananas"]),
             claim("beans", "Dried beans $1.689 to $1.615/lb", "general", B27["beans"]),
             claim("eggs", "Eggs $2.712 to $2.301", "general", B27["eggs"])])

# ---- Jan 9 B (Saturday tiers): produce and protein per pound at US averages
post(id="f14-tiers-us-average-produce-protein", day=38, slot="B", format="carousel", style="tiers", series="smart_tip",
     series_label="2027 BUDGET", cta_keyword="GUIDE",
     topic="Budget, middle or splurge at US average prices: produce and protein per lb (BLS)",
     hooks=[H("number", "Bananas: 65 cents a pound. Tomatoes: $2.53.", "Bananas 65¢, tomatoes $2.53"),
            H("question", "Cheapest produce per pound in America?", "Cheapest produce per pound?"),
            H("myth", "Dried beans cost a quarter of ground beef per pound.", "Beans: 1/4 the price of beef")],
     chosen_hook=0,
     source="BLS average prices via FRED, Dec 27, 2026",
     slides=[
         {"type": "gen_photo", "photo": "three-plates-spread", "sub": "Budget, middle or splurge? US average prices per pound"},
         {"type": "tiers", "title": "Produce", "photo_query": "fresh produce", "columns": [
             {"gen": "bananas-bunch", "price": "$0.65", "unit": "per lb", "name": "Bananas (Nov)"},
             {"gen": "navel-oranges", "price": "$1.72", "unit": "per lb", "name": "Navel oranges (Sep, latest)"},
             {"photo_query": "fresh tomatoes", "price": "$2.53", "unit": "per lb", "name": "Field-grown tomatoes (Nov)"}],
          "takeaway": "Tomatoes cost nearly 4x bananas"},
         {"type": "tiers", "title": "Protein", "photo_query": "protein foods", "columns": [
             {"gen": "dried-pinto-beans", "price": "$1.62", "unit": "per lb", "name": "Dried beans (Nov)"},
             {"gen": "cheddar-block", "price": "$5.78", "unit": "per lb", "name": "Cheddar cheese (Nov)"},
             {"photo_query": "raw ground beef", "photo_id": 783564, "price": "$6.76", "unit": "per lb",
              "name": "Ground beef, 100% beef (Nov)"}],
          "takeaway": "Dried beans: a quarter of ground beef per pound"},
         {"type": "cta", "title": "Want Austin prices?", "body": KEYWORD_CTA}],
     caption="Budget, middle or splurge, at US average prices from the Bureau of Labor Statistics (per pound).\n\nProduce: "
             "bananas $0.65 (Nov), navel oranges $1.72 (Sep, latest), field-grown tomatoes $2.53 (Nov)\nProtein: dried "
             "beans $1.62, cheddar $5.78, ground beef $6.76 (Nov)\n\n" + NAT27,
     cta="Which tier is in your cart this week?",
     first_comment="Source: BLS average price data via FRED, read Dec 27, 2026.",
     claims=[claim("produce", "Bananas $0.645, oranges $1.723 (Sep), tomatoes $2.532 per lb", "general",
                   B27["bananas"], B27["oranges"], B27["tomatoes"]),
             claim("protein", "Dried beans $1.615, cheddar $5.783, ground beef $6.761 per lb", "general",
                   B27["beans"], B27["cheddar"], B27["beef"])])

# ---- Jan 10 B: organic labels myth/fact
post(id="v39-organic-label-myths", day=39, slot="B", format="carousel", series="label_breakdown",
     topic="Myth or fact: organic labels (USDA AMS)",
     hooks=[H("myth", '"Organic" doesn\'t always mean 100%.', "Organic ≠ always 100%"),
            H("number", "3 organic labels: 100%, 95% and 70%.", "100%, 95%, 70%"),
            H("question", "Is \"made with organic\" really organic?", "Made with organic = organic?")], chosen_hook=0,
     slideshow=False,
     slides=[
         {"type": "gen_photo", "photo": "baby-carrots-bowl", "sub": "Myth or fact: organic labels"},
         {"type": "myth_fact", "myth": '"Organic" means 100% organic',
          "fact": 'At least 95%. Only "100% organic" means every ingredient.',
          "myth_query": "grocery store aisle", "fact_query": "organic vegetables", "source": "USDA AMS, organic labeling"},
         {"type": "myth_fact", "myth": '"Made with organic" can show the USDA seal',
          "fact": "No. It needs 70% organic ingredients and can't use the seal anywhere.",
          "myth_query": "food packaging", "fact_query": "grocery shopping", "source": "USDA AMS, organic labeling"},
         {"type": "myth_fact", "myth": "Salt and water count toward the percentage",
          "fact": "They don't. USDA leaves them out of the organic percentage.",
          "myth_query": "salt", "fact_query": "glass of water", "source": "USDA AMS, organic labeling"},
         {"type": "cta", "title": "Which one surprised you?", "body": KEYWORD_CTA}],
     caption="USDA AMS organic labels:\n\n100% organic: every ingredient, salt and water excluded\nOrganic: at least 95%\n"
             "Made with organic ___: at least 70%, and no USDA organic seal\n\nOnly the first two can carry the seal.",
     cta=KEYWORD_CTA,
     first_comment="Source: USDA AMS, Labeling Organic Products, read Dec 27, 2026.",
     claims=[claim("organic", "Organic label percentages and the seal rule", "definition", S27["organic"])])


def safety_c27(pid, day, topic, hooks, beats, caption, claim_text, source):
    post(id=pid, day=day, slot="C", format="reel", series="smart_tip", topic=topic, hashtags=TT_TAGS,
         hooks=[H(*h) for h in hooks],
         beats=[{"visual": "title", "say": "", "screen": "", "sub": topic}]
               + [{"visual": "fact", "kicker": k, "screen": sc, "say": sa} for k, sc, sa in beats]
               + [{"visual": "cta", "screen": "Send this to whoever's cooking", "sub": FOLLOW,
                   "say": "Send this to whoever's cooking."}],
         caption=caption, cta="Follow for more grocery tips.", first_comment=SRC27,
         claims=[claim("fs", claim_text, "definition", source)])


# ---- TikTok slot C, Jan 4 - Jan 10
safety_c27("c33-raw-eggs-five-weeks", 33, "Raw eggs keep 3 to 5 weeks in the fridge",
           [("number", "Raw eggs last 3 to 5 weeks in the fridge.", "Raw eggs: 3-5 weeks"),
            ("question", "How long are eggs good in the fridge?", "How long are eggs good?"),
            ("warning", "Don't freeze eggs in the shell.", "Don't freeze them in the shell")],
           [("Raw, in shell", "3 to 5 weeks", "Raw eggs in the shell keep three to five weeks in the fridge."),
            ("Hard-cooked", "1 week", "Hard-cooked eggs? One week."),
            ("Freezer", "Not in the shell", "Freezing? Beat them first. Never in the shell.")],
           "FoodSafety.gov: raw eggs in shell 3 to 5 weeks in the fridge; hard-cooked eggs 1 week; don't freeze eggs "
           "in the shell.", "Egg storage times", S27["cold"])
safety_c27("c34-ground-beef-160", 34, "Ground beef is done at 160°F",
           [("number", "Ground beef: 160°F. Steak: 145°F.", "Ground beef: 160°F"),
            ("question", "Why does a burger need a higher temp than a steak?", "Burger vs steak temp"),
            ("myth", "Color doesn't tell you a burger is done.", "Use a thermometer")],
           [("Ground beef or pork", "160°F", "Ground beef and pork are done at one sixty."),
            ("Steaks, chops, roasts", "145°F", "Steaks, chops and roasts, one forty-five..."),
            ("Then", "Rest 3 minutes", "plus a three minute rest.")],
           "FoodSafety.gov: ground beef and pork 160°F; steaks, chops and roasts 145°F with a 3-minute rest.",
           "Ground meat 160F, whole cuts 145F plus rest", S27["temps"])
safety_c27("c35-poultry-165", 35, "All chicken and turkey: 165°F",
           [("number", "Every kind of chicken: 165°F.", "All poultry: 165°F"),
            ("question", "Does chicken breast and chicken thigh need the same temp?", "Breast vs thigh temp?"),
            ("myth", "Ground chicken isn't 160°F like ground beef.", "Ground chicken: 165°F")],
           [("Whole bird or pieces", "165°F", "All poultry is done at one sixty-five."),
            ("Ground chicken or turkey", "165°F too", "Ground chicken too. Not one sixty."),
            ("Leftovers", "165°F", "And reheat leftovers to one sixty-five.")],
           "FoodSafety.gov: all poultry, including ground poultry, 165°F; leftovers 165°F.",
           "All poultry 165F", S27["temps"])
safety_c27("c36-pizza-four-days", 36, "Leftover pizza: 3 to 4 days in the fridge",
           [("number", "Leftover pizza: 3 to 4 days.", "Leftover pizza: 3-4 days"),
            ("question", "How long is leftover pizza good?", "How long is pizza good?"),
            ("warning", "Pizza left out overnight? Toss it.", "Out overnight? Toss it")],
           [("Fridge", "3 to 4 days", "Leftover pizza keeps three to four days in the fridge."),
            ("Freezer", "1 to 2 months", "Frozen, one to two months for best quality."),
            ("Counter", "2 hours max", "And don't leave it out more than two hours.")],
           "FoodSafety.gov: pizza 3 to 4 days in the fridge, 1 to 2 months frozen. USDA FSIS: refrigerate within 2 "
           "hours.", "Pizza leftovers storage", S27["cold"], )
safety_c27("c37-bacon-one-week", 37, "Bacon keeps 1 week in the fridge",
           [("number", "Bacon: 1 week in the fridge.", "Bacon: 1 week"),
            ("question", "How long does bacon last after you open it?", "How long does bacon last?"),
            ("warning", "Raw sausage only gets 1 to 2 days.", "Sausage: 1-2 days")],
           [("Bacon", "1 week", "Bacon keeps a week in the fridge."),
            ("Freezer", "1 month", "Frozen, a month for best quality."),
            ("Raw sausage", "1 to 2 days", "Raw sausage? Only one to two days.")],
           "FoodSafety.gov: bacon 1 week in the fridge, 1 month frozen; raw sausage 1 to 2 days, 1 to 2 months frozen.",
           "Bacon and sausage storage", S27["cold"])
safety_c27("c38-counter-two-hours", 38, "The 2-hour rule for leftovers",
           [("number", "2 hours on the counter. That's it.", "2 hours max"),
            ("question", "Left dinner out overnight?", "Out overnight?"),
            ("warning", "Above 90°F, it's only 1 hour.", "Hot day: 1 hour")],
           [("Room temp", "2 hours", "Refrigerate leftovers within two hours."),
            ("Above 90°F", "1 hour", "If it's over ninety, one hour."),
            ("Past that", "Toss it", "Past that? Toss it.")],
           "USDA FSIS: refrigerate leftovers within 2 hours; discard perishable food left out more than 2 hours, or 1 "
           "hour above 90°F.", "Two-hour rule", S27["leftovers"])
safety_c27("c39-frozen-leftovers-safe", 39, "Frozen leftovers are safe indefinitely",
           [("myth", "Frozen leftovers don't go bad. They just taste worse.", "Frozen ≠ unsafe"),
            ("number", "Leftovers: 3 to 4 days fridge, 3 to 4 months freezer.", "3-4 days, 3-4 months"),
            ("question", "Is that 6-month-old frozen chili safe?", "6-month-old frozen chili?")],
           [("Fridge", "3 to 4 days", "Leftovers keep three to four days in the fridge."),
            ("Freezer", "3 to 4 months", "Frozen, three to four months for best quality."),
            ("After that", "Safe, less flavor", "After that? Still safe. Just drier and less flavor.")],
           "USDA FSIS: leftovers 3 to 4 days in the fridge or 3 to 4 months frozen; frozen leftovers are safe "
           "indefinitely but lose moisture and flavor.", "Frozen leftovers quality vs safety", S27["leftovers"])

# ---- Moves (Dec 27 weekly run): posts that fail verification on their dates go past the 14-day window
_MOVES27B = {"d09a-grass-fed": 45, "d15b-peanut-butter-labels": 46, "d14a-two-week-recap": 47,
             "f01-tags-heb-breakfast": 48, "d10a-farm-veg-sweet-potato": 49}
for _p in POSTS:
    if _p["id"] in _MOVES27B:
        _p["day"] = _MOVES27B[_p["id"]]



# =========================================================== REVAMP JAN 1 2027
# John: "I want you to revamp the content." "Repetitive and the topic of holiday foods." Older posts dated day 31 or
# later are retired and replaced by content/revamp_2027.py. New weeks go in a module like that one.
import sys as _sys  # noqa: E402
_sys.path.insert(0, str(HERE))
import revamp_2027  # noqa: E402

for _p in [p for p in POSTS if p["day"] >= revamp_2027.FIRST_DAY]:
    POSTS.remove(_p)
    RETIRED.append(_p)
revamp_2027.build(post, H, claim)


def write():
    (HERE / "retired").mkdir(exist_ok=True)
    for d in ("posts", "evergreen", "retired"):
        for p in (HERE / d).glob("*.yaml"):
            p.unlink()
    for p in POSTS:
        (HERE / "posts" / f"{p['id']}.yaml").write_text(yaml.safe_dump(p, sort_keys=False, allow_unicode=True, width=110))
    for p in RETIRED:
        (HERE / "retired" / f"{p['id']}.yaml").write_text(yaml.safe_dump(p, sort_keys=False, allow_unicode=True, width=110))
    for p in EVERGREEN:
        (HERE / "evergreen" / f"{p['id']}.yaml").write_text(yaml.safe_dump(p, sort_keys=False, allow_unicode=True, width=110))
    with (HERE / "calendar.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["day", "slot", "time_ct", "format", "series", "post_id", "topic", "status", "gaps"])
        for p in sorted(POSTS, key=lambda p: (p["day"], p["slot"])):
            status = "needs footage approval" if p["requires_footage_approval"] else (
                "verification gap" if p["verification_gaps"] else "sourced")
            w.writerow([p["day"], p["slot"], {"A": "12:00", "B": "18:00", "C": "20:30"}[p["slot"]], p["format"], p["series"],
                        p["id"], p["topic"], status, " | ".join(p["verification_gaps"])])
    print(len(POSTS), "calendar posts,", len(EVERGREEN), "evergreen")


if __name__ == "__main__":
    write()
