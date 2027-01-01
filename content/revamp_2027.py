"""January 2027 revamp (John, Jan 1 2027: the content was "repetitive" and about holiday foods).

Every calendar post from day 31 (Sat Jan 2) on. Rules, enforced by tests/test_variety.py:
- each post has a `subject`, and no subject comes back within variety.min_gap_days in any slot;
- no holiday foods or holiday wording;
- Austin places and food finds first; national label or storage rules are the exception;
- the bold look (rg/bold.py), one color per post, and neighbors use different layouts.
"""
from __future__ import annotations

D = "2027-01-01"
FIRST_DAY = 31


def src(url, kind, evidence, checked=D):
    return {"url": url, "checked": checked, "kind": kind, "evidence": evidence}


TFM_FRESH = src("https://texasfarmersmarket.org/fresh-at-the-market", "market_organizer",
                "Lists for Bell (Sat Jan 2) and Mueller (Sun Jan 3): Munkebo Farm black garlic; Growtopia oyster, lion's mane, "
                "trumpet, chestnut mushrooms; HiFi Mycology mushrooms; Emadi Acres sunchokes, fresh ginger, citrus; Bernhardt's "
                "daikon and watermelon radish; Vermillion living lettuce, hothouse tomatoes")
MUELLER = src("https://texasfarmersmarket.org/mueller", "market_organizer",
              "Sundays 10am-2pm, 2006 Philomena St, year-round; 120+ vendors; producers from within 150 miles")
BELL = src("https://texasfarmersmarket.org/bell/", "market_organizer",
           "Saturdays 9am-1pm, 200 S Bell Blvd, Cedar Park; the market that used to be at Lakeline", "2026-12-30")
SFC = src("https://sustainablefoodcenter.org/farmers-market", "market_organizer",
          "Saturdays 9am-1pm, Toney Burger Center, 3200 Jones Rd; downtown market merged in Dec 5 2026; SNAP matched $1 for $1 "
          "up to $30")
DOMAIN = src("https://www.domainfarmersmarket.com", "market_organizer", "Every Sunday 12-4 PM at the Domain")
ZILKER = src("https://zilkermarket.org", "market_organizer", "2nd Sundays 10am-2pm, 1900 Bluebonnet Ln; next market Jan 10")
GEORGE = src("https://farmergeorge.market", "market_organizer",
             "Hutto Farmers Market, Lowe's, 201 Ed Schmidt Blvd, every Sunday 11am-3pm, grand opening Jan 3 2027; Round Rock "
             "Saturdays 10am-2pm, 2111 N I-35; South Austin last Sundays from Jan 31; Shoal Creek Lowe's first Sundays from Feb 7; RR 620 N Lowe's second "
             "Sundays from Feb 14; all 11am-3pm")
TAX = src("https://comptroller.texas.gov/taxes/publications/96-280.php", "government_data",
          "Texas Comptroller Pub. 96-280: candy, ice, soft drinks taxable; individual-size snacks (under 2.5 oz or one serving) "
          "taxable, multi-packs not; juice over 50% not taxable; store-heated food taxable, customer-microwaved not")
MILAGRO = src("https://order.online/store/tortilleria-el-milagro-austin-2819579", "farm_storefront",
              "Tortilleria El Milagro, 905 E 7th St, online order prices: yellow corn tortillas 72 ct $5.20, 30 ct $2.60; "
              "fresh masa $5.50; homestyle flour 8 in 10 ct $3.41")
GUERRILLA = src("https://guerrillagrocers.com", "farm_storefront",
                "Reserve online, pick up from fridges inside 10th Planet Austin, 4509 Freidrich Ln Ste 210; Mon-Fri 6am-8pm, "
                "Sat-Sun 9am-2pm; quarter cow $1,250")
BOGGY = src("https://www.boggycreekfarm.com", "farm_storefront",
            "'Feeding Austin Since 1841'; five acres, two miles east of downtown; farm stand Wed-Sat 8am-1pm, 3414 Lyons Rd")
HIFI = src("https://texasfarmersmarket.org/bell-vendors/hifi-mycology", "market_organizer",
           "'They grow about 1,000 pounds of mushrooms per week from their farm - the only urban mushroom farm in Austin!'")
SNAP = src("https://texasfarmersmarket.org/snap-wic", "market_organizer",
           "SNAP dollars doubled up to $30 for fruit and vegetables every market day; start at the Food Access Booth")
COTTAGE = src("https://www.dshs.texas.gov/retail-food-establishments/permits-retail-food-establishments/"
              "texas-cottage-food-production", "standard",
              "Label line: THIS PRODUCT WAS PRODUCED IN A PRIVATE RESIDENCE THAT IS NOT SUBJECT TO GOVERNMENTAL LICENSING OR "
              "INSPECTION. Income cap $150,000; may sell at farmers markets, farm stands and stores")
SEASON = src("https://foodsafety.tamu.edu/files/2016/03/English-produce-availability-handout.pdf", "standard",
             "Texas produce availability. January: beets, broccoli, cabbage, carrots, grapefruit, greens, oranges, spinach, sweet "
             "potatoes, turnips. Strawberries from March, tomatoes from April")
LAKEWAY = src("https://lakewaynightsmarket.org", "market_organizer", "Wednesdays 4-8pm, 2300 Lohmans Spur Rd", "2026-12-30")
DRIP = src("https://www.drippingspringstx.gov/farmersmarket", "market_organizer",
           "Wednesdays 3-6pm, 1042 Event Center Dr, year-round", "2026-12-30")
LONE = src("https://lonestarfarmersmarket.com", "market_organizer",
           "Steiner Ranch Thursdays 4-7pm, 2900 N Quinlan Park Rd; Springdale General Sundays 10am-2pm", "2026-12-30")
RADIUS = src("https://www.eatradius.com", "farm_storefront",
             "'A farmer's market every day'; whole-animal butcher and grocery, 1912 E 7th St, daily 10am-8pm")
LOCALP = src("https://www.localpastures.farm/", "farm_storefront",
             "Farm store from Belle Vie Farm and Shirttail Creek Farm; 5501 N Lamar B110 daily 9am-7pm; 1301 W Oltorf")
COYOTE = src("https://www.coyotecreekfarm.com", "farm_storefront",
             "Self-serve honor store on the farm, 13817 Klaus Ln, Elgin, daily 9am to sunset", "2026-12-30")
DESI = src("https://communityimpact.com/austin/northwest-austin/2022/05/27/south-asian-grocery-store-cafeteria-has-two-austin-locations", "general",
           "Community Impact, May 27 2022: Desi Brothers, 3421 W William Cannon and 2506 W Parmer, daily 10am-9pm; fresh roti, "
           "sugar cane juice, spices, dals")
QUALITY = src("https://qualityseafoodmarket.com/austin-quality-seafood-market-market", "farm_storefront",
              "Fish market Wed-Sat 10:30am-5pm, 5621 Airport Blvd")
RICHARDSON = src("https://www.richardsonfarms.com/order-form", "farm_storefront",
                 "Order by Friday noon for Saturday pickup at Barton Creek or Wolf Ranch market")


def vendor(slug, evidence, market="bell-vendors"):
    return src(f"https://texasfarmersmarket.org/{market}/{slug}", "market_organizer", evidence)


def build(post, H, claim):
    def reel(**kw):
        post(slot="A", format="reel", style="bold", series_label="AUSTIN FINDS", **dict(dict(series="smart_tip"), **kw))

    def deck(**kw):
        post(slot="B", format="carousel", style="bold", series_label="AUSTIN FINDS", **dict(dict(series="smart_tip"), **kw))

    # ------------------------------------------------------------------ Sat Jan 2
    reel(id="n01-mueller-odd-five", day=31, subject="mueller-finds", cta_keyword="MAP",
         topic="Five things at the Mueller farmers market you won't see on a normal shelf",
         hooks=[H("local", "I read the whole vendor list for Mueller tomorrow. Five things stopped me.",
                  "5 odd things at Mueller tomorrow"),
                H("question", "Have you ever cooked a mushroom that looks like a pom-pom?", "The pom-pom mushroom"),
                H("number", "Five things to try at Mueller.", "5 things to try at Mueller")],
         chosen_hook=0,
         beats=[
             {"kind": "hook", "bg": "pink", "text": "5 odd things at Mueller tomorrow", "photos": ["watermelon-radish", "lions-mane"],
              "say": "I read the whole vendor list for the Mueller farmers market tomorrow... and five things stopped me."},
             {"kind": "hook", "bg": "forest", "text": "Black garlic", "sub": "Munkebo Farm, Manor", "photo": "black-garlic",
              "say": "One. Black garlic, from Munkebo Farm in Manor."},
             {"kind": "hook", "bg": "lilac", "text": "Lion's mane", "sub": "Growtopia", "photo": "lions-mane",
              "say": "Two. Lion's mane. It's a mushroom... and it looks like a pom-pom."},
             {"kind": "hook", "bg": "butter", "text": "Watermelon radish", "sub": "Bernhardt's Farm, Elgin",
              "photo": "watermelon-radish", "say": "Three. Watermelon radish. Plain on the outside, hot pink in the middle."},
             {"kind": "hook", "bg": "sky", "text": "Living lettuce", "sub": "Vermillion Farms", "photo": "living-lettuce",
              "say": "Four. Living lettuce from Vermillion Farms."},
             {"kind": "rows", "bg": "tomato", "text": "And number five...",
              "rows": [["Sunchokes", "Emadi Acres, Lockhart"], ["Sunday", "10 AM to 2 PM"], ["Where", "2006 Philomena St"]],
              "photo": "sweet-potatoes-raw", "say": "And five, sunchokes, from a half acre farm in Lockhart. Which one are you trying first?"}],
         caption="Five things vendors listed for the Mueller farmers market on Sunday, Jan 3: black garlic (Munkebo Farm), lion's "
                 "mane (Growtopia), watermelon radish (Bernhardt's Farm), living lettuce (Vermillion Farms) and sunchokes (Emadi "
                 "Acres).\n\nSundays 10 AM to 2 PM, 2006 Philomena St. Lists change, so go early.",
         cta="Which one would you try first?",
         first_comment="Source: Texas Farmers' Market, Fresh at the Market list for Jan 3, checked Jan 1, 2027.",
         claims=[claim("list", "Vendors list these five items for Mueller on Jan 3", "availability", TFM_FRESH),
                 claim("hours", "Mueller market Sundays 10-2, 2006 Philomena St", "general", MUELLER)])

    deck(id="n02-texas-january", day=31, subject="texas-season", cta_keyword="MAP", bg="orange",
         topic="What Texas farms grow in January",
         hooks=[H("local", "What Texas is growing right now", "Texas is growing this right now"),
                H("number", "10 Texas crops in season in January", "10 Texas crops in season"),
                H("question", "Is that grapefruit from Texas?", "Is that grapefruit from Texas?")],
         chosen_hook=0,
         slides=[
             {"type": "bold_cover", "title": "", "sub": "January edition. Save it for the market.",
              "photos": ["grapefruit", "beets", "carrots"]},
             {"type": "bold_item", "bg": "pink", "photo": "grapefruit", "kicker": "CITRUS", "title": "Grapefruit and oranges",
              "lines": ["Both are on the Texas list for January."]},
             {"type": "bold_item", "bg": "forest", "photo": "collard-greens", "kicker": "GREENS", "title": "Greens, spinach, cabbage",
              "lines": ["Cool-weather crops. Broccoli too."]},
             {"type": "bold_item", "bg": "butter", "photo": "beets", "kicker": "ROOTS", "title": "Beets, carrots, turnips",
              "lines": ["Sweet potatoes are on the list as well."]},
             {"type": "bold_split", "bg": "sky", "title": "Now vs. later", "heads": ["JANUARY", "WAIT"],
              "left": ["Grapefruit", "Oranges", "Beets", "Broccoli", "Carrots", "Spinach"],
              "right": [["Strawberries", "from March"], ["Tomatoes", "from April"]],
              "source": "Texas A&M AgriLife produce availability chart. Field crops; hothouses differ."}],
         caption="In season in Texas in January: grapefruit, oranges, beets, broccoli, cabbage, carrots, greens, spinach, sweet "
                 "potatoes and turnips. Strawberries start in March and field tomatoes in April.\n\nBuying local this weekend? "
                 "This is your list.",
         cta="What's the best thing you've bought at an Austin market lately?",
         first_comment="Source: Texas A&M produce availability chart, checked Jan 1, 2027.",
         claims=[claim("season", "Texas January produce list; strawberries from March, tomatoes from April", "general", SEASON)])

    # ------------------------------------------------------------------ Sun Jan 3
    reel(id="n03-taxed-or-not", day=32, subject="sales-tax", cta_keyword="GUIDE",
         topic="Same snack, different tax: how Texas taxes groceries",
         hooks=[H("question", "Texas taxes one of these ice creams and not the other. Which one?", "Texas taxes ONE of these"),
                H("myth", "Groceries aren't all tax free in Texas.", "Groceries aren't all tax free"),
                H("number", "Three grocery items where size changes the tax.", "Size changes the tax")],
         chosen_hook=0,
         beats=[
             {"kind": "hook", "bg": "tomato", "text": "Texas taxes ONE of these", "photos": ["ice-cream-bar", "ice-cream-tub"],
              "say": "Texas taxes one of these, and not the other... Can you guess which?"},
             {"kind": "versus", "bg": "sky", "bg2": "cream", "source": "Texas Comptroller, Publication 96-280",
              "left": {"photo": "ice-cream-bar", "label": "One ice cream bar", "stamp": "TAXED"},
              "right": {"photo": "ice-cream-tub", "label": "A whole tub", "stamp": "NO TAX", "ok": True},
              "say": "A single ice cream bar? Taxed. A whole tub? No tax."},
             {"kind": "versus", "bg": "butter", "bg2": "forest", "source": "Texas Comptroller, Publication 96-280",
              "left": {"photo": "roast-chicken", "label": "The store heats it", "stamp": "TAXED"},
              "right": {"photo": "leftovers-container", "label": "You microwave it there", "stamp": "NO TAX", "ok": True},
              "say": "If the store heats your food, it's taxed. If you use their microwave yourself... it isn't."},
             {"kind": "versus", "bg": "pink", "bg2": "sky", "source": "Texas Comptroller, Publication 96-280",
              "left": {"photo": "bag-of-ice", "label": "Bag of ice", "stamp": "TAXED"},
              "right": {"photo": "coffee-beans", "label": "Bag of coffee", "stamp": "NO TAX", "ok": True},
              "say": "And my favorite. A bag of ice is taxed, and a bag of coffee isn't. Did you know that one?"}],
         caption="Most groceries are tax free in Texas, with odd exceptions. One ice cream bar is taxed and a tub isn't. Food the "
                 "store heats is taxed, and food you microwave yourself isn't. Ice is taxed. Coffee beans aren't.\n\nFrom the "
                 "Texas Comptroller's grocery store guide.",
         cta="Which one surprised you?",
         first_comment="Source: Texas Comptroller, Publication 96-280, checked Jan 1, 2027.",
         claims=[claim("tax", "Texas sales tax treatment of bars vs tubs, heated food, ice and coffee", "general", TAX)])

    deck(id="n04-your-market-moved", day=32, subject="market-moves", cta_keyword="MAP", bg="butter",
         topic="Austin farmers markets that moved, switched days or just opened",
         hooks=[H("warning", "Your farmers market may have moved", "Your farmers market may have moved"),
                H("number", "5 Austin market changes to know", "5 Austin market changes"),
                H("question", "Is your market still there?", "Is your market still there?")],
         chosen_hook=0,
         slides=[
             {"type": "bold_cover", "title": "", "sub": "5 changes around Austin. Check before you drive.", "photos": ["farm-stand"]},
             {"type": "bold_item", "bg": "tomato", "photo": "veg-crate", "kicker": "MERGED", "title": "Downtown market",
              "lines": ["Joined the Toney Burger market on Dec 5.", "Saturdays 9 to 1, 3200 Jones Rd."]},
             {"type": "bold_item", "bg": "forest", "photo": "carrots", "kicker": "MOVED", "title": "Lakeline to Bell",
              "lines": ["Texas Farmers' Market is now in Cedar Park.", "Saturdays 9 to 1, 200 S Bell Blvd."]},
             {"type": "bold_item", "bg": "sky", "photo": "orange", "kicker": "NEW DAY", "title": "The Domain",
              "lines": ["Sundays noon to 4. It used to be Saturdays.", "One vendor lists another move mid-January, so check first."]},
             {"type": "bold_item", "bg": "pink", "photo": "herbs", "kicker": "NEW", "title": "Zilker Elementary",
              "lines": ["Second Sunday of the month, 10 to 2.", "Next one: Jan 10, 1900 Bluebonnet Ln."]},
             {"type": "bold_item", "bg": "lilac", "photo": "cabbage", "kicker": "OPENS JAN 3", "title": "Hutto, at the Lowe's",
              "lines": ["Every Sunday 11 to 3.", "201 Ed Schmidt Blvd."]}],
         caption="Five market changes around Austin. Downtown merged into Toney Burger (Saturdays 9 to 1). Texas Farmers' Market "
                 "left Lakeline for Bell Blvd in Cedar Park. The Domain runs Sundays noon to 4. Zilker Elementary hosts one every "
                 "second Sunday. Hutto gets a new Sunday market at the Lowe's.\n\nSave this before your next market run.",
         cta="Which market do you go to?",
         first_comment="Sources: each market's own site, checked Dec 30, 2026 to Jan 1, 2027.",
         claims=[claim("sfc", "Downtown market merged into Toney Burger Dec 5", "general", SFC),
                 claim("bell", "TFM Lakeline is now at Bell", "general", BELL),
                 claim("domain", "Domain market Sundays 12-4", "general", DOMAIN),
                 claim("zilker", "Zilker market 2nd Sundays, next Jan 10", "general", ZILKER),
                 claim("hutto", "Hutto market opens Jan 3, Sundays 11-3", "general", GEORGE)])

    # ------------------------------------------------------------------ Mon Jan 4
    reel(id="n05-72-tortillas", day=33, subject="tortillas", cta_keyword="GUIDE",
         topic="72 corn tortillas for $5.20 from an East 7th tortilleria",
         hooks=[H("number", "Seventy-two corn tortillas, five dollars and twenty cents.", "72 corn tortillas. $5.20."),
                H("local", "There's a tortilla factory on East 7th.", "The tortilla factory on East 7th"),
                H("question", "How many tortillas does five bucks get you?", "How many tortillas for $5?")],
         chosen_hook=0,
         beats=[
             {"kind": "hook", "bg": "butter", "text": "72 corn tortillas.", "photo": "corn-tortillas", "price": "$5.20",
              "say": "Seventy-two corn tortillas... for five dollars and twenty cents."},
             {"kind": "hook", "bg": "tomato", "text": "About 7 cents each", "sub": "Tortilleria El Milagro, 905 E 7th St",
              "photo": "corn-tortillas", "say": "That's about seven cents each, at El Milagro on East Seventh."},
             {"kind": "rows", "bg": "forest", "text": "Also on the order page", "source": "Online order prices, checked Jan 1, 2027",
              "rows": [["30 corn", "$2.60"], ["10 flour, 8 inch", "$3.41"], ["Fresh masa", "$5.50"]], "photo": "flour-tortillas",
              "say": "I checked their order page. Thirty corn, two sixty. Ten flour, three forty-one. And they sell fresh masa."},
             {"kind": "hook", "bg": "orange", "text": "Corn or flour?", "photos": ["corn-tortillas", "flour-tortillas"],
              "say": "So settle it. Corn, or flour?"}],
         caption="72 yellow corn tortillas for $5.20 at Tortilleria El Milagro, 905 E 7th St. That's about 7 cents each.\n\nAlso on "
                 "their order page: 30 corn for $2.60, ten 8-inch flour for $3.41, and fresh masa for $5.50. Online order prices "
                 "from Jan 1, so the counter may differ.",
         cta="Corn or flour?",
         first_comment="Source: Tortilleria El Milagro online order page, checked Jan 1, 2027.",
         claims=[claim("price", "72 ct yellow corn $5.20; 30 ct $2.60; flour 8 in 10 ct $3.41; masa $5.50", "price", MILAGRO)])

    deck(id="n06-not-the-big-store", day=33, subject="specialty-grocers", cta_keyword="GUIDE", bg="sky",
         topic="Austin food shops that do one thing well",
         hooks=[H("local", "5 Austin shops that do one thing well", "5 Austin shops that do one thing well"),
                H("question", "Where do you buy fish in Austin?", "Where do you buy fish in Austin?"),
                H("number", "5 stops that aren't the big store", "5 stops that aren't the big store")],
         chosen_hook=0,
         slides=[
             {"type": "bold_cover", "title": "", "sub": "For the thing you can't find at the big store.",
              "photos": ["whole-snapper", "corn-tortillas", "ribeye-raw"]},
             {"type": "bold_item", "bg": "tomato", "photo": "whole-snapper", "kicker": "FISH", "title": "Quality Seafood",
              "lines": ["5621 Airport Blvd", "Fish market Wed to Sat, 10:30 to 5"]},
             {"type": "bold_item", "bg": "forest", "photo": "ribeye-raw", "kicker": "MEAT", "title": "Radius",
              "lines": ["1912 E 7th St, daily 10 to 8", "Whole-animal butcher with a Texas-farm grocery"]},
             {"type": "bold_item", "bg": "butter", "photo": "roti-stack", "kicker": "INDIAN", "title": "Desi Brothers",
              "lines": ["W William Cannon and W Parmer", "Fresh roti, spices, dals"]},
             {"type": "bold_item", "bg": "orange", "photo": "corn-tortillas", "kicker": "TORTILLAS", "title": "El Milagro",
              "lines": ["905 E 7th St", "Corn, flour, fresh masa"]},
             {"type": "bold_item", "bg": "pink", "photo": "eggs-carton", "kicker": "FARM STORE", "title": "Local Pastures",
              "lines": ["5501 N Lamar and 1301 W Oltorf", "Run by two farms: pork, duck, chicken, beef"]}],
         caption="Five Austin stops for one good thing: fish at Quality Seafood, whole-animal butchery at Radius, fresh roti at "
                 "Desi Brothers, tortillas at El Milagro, and farm meat at Local Pastures.\n\nHours change, so check before you go.",
         cta="What's the best specialty food shop we left out?",
         first_comment="Sources: each shop's own site, checked Jan 1, 2027; Desi Brothers from Community Impact (May 2022).",
         claims=[claim("shops", "Shop addresses, hours and what they sell", "general", QUALITY, RADIUS, DESI, MILAGRO, LOCALP)])

    # ------------------------------------------------------------------ Tue Jan 5
    reel(id="n07-weeknight-markets", day=34, subject="weeknight-markets", cta_keyword="MAP",
         topic="Farmers markets near Austin on Wednesday and Thursday afternoons",
         hooks=[H("myth", "Farmers markets aren't only a weekend thing.", "Farmers markets. On a weeknight."),
                H("local", "Three markets you can hit after work.", "3 markets after work"),
                H("question", "Did you know you can go on a Wednesday?", "A market on a Wednesday?")],
         chosen_hook=0,
         beats=[
             {"kind": "hook", "bg": "forest", "text": "Farmers markets. On a weeknight.", "photo": "broccoli",
              "say": "You don't have to get up on Saturday. There are farmers markets around here... on weeknights."},
             {"kind": "map", "bg": "lilac", "text": "Three to try this week",
              "pins": [{"name": "Dripping Springs", "lat": 30.2189, "lng": -98.0879, "note": "Wed 3-6 PM"},
                       {"name": "Lakeway", "lat": 30.338, "lng": -97.9716, "note": "Wed 4-8 PM"},
                       {"name": "Steiner Ranch", "lat": 30.3688, "lng": -97.893, "note": "Thu 4-7 PM"}],
              "say": "Wednesday, Dripping Springs, three to six. Also Wednesday, Lakeway, four to eight. And Thursday, Steiner "
                     "Ranch, four to seven."},
             {"kind": "hook", "bg": "orange", "text": "Who's going?", "sub": "No alarm clock needed.",
              "photos": ["carrots", "eggs-carton"], "say": "No alarm clock needed. Which one's closest to you?"}],
         caption="Weeknight farmers markets around Austin:\nWed 3 to 6 PM, Dripping Springs Ranch Park\nWed 4 to 8 PM, Lakeway "
                 "Nights, 2300 Lohmans Spur\nThu 4 to 7 PM, Lone Star at Steiner Ranch\n\nCheck the market's page if the weather "
                 "looks bad.",
         cta="Which one's closest to you?",
         first_comment="Sources: each market's own site, checked Dec 30, 2026.",
         claims=[claim("hours", "Weekday market days and hours", "general", DRIP, LAKEWAY, LONE)])

    deck(id="n08-preorder-deadlines", day=34, subject="farm-preorders", cta_keyword="MAP", bg="lilac",
         topic="Order deadlines for picking up farm food at Austin markets",
         hooks=[H("warning", "Farm food sells out. Order by these times.", "Order your farm food by..."),
                H("number", "5 farm order deadlines", "5 farm order deadlines"),
                H("question", "Did you miss the cutoff?", "Did you miss the cutoff?")],
         chosen_hook=0,
         slides=[
             {"type": "bold_cover", "title": "", "sub": "5 farms, 5 cutoffs. Pick up at the weekend market.",
              "photos": ["eggs-carton", "raw-bacon", "beets"]},
             {"type": "bold_rows", "bg": "cream", "title": "Thursday", "photo": "sweet-potatoes-raw", "sub": "Text the farm",
              "rows": [["Noon", "Munkebo Farm, Manor: beef, pork, eggs"],
                       ["5 PM", "Bernhardt's Farm, Elgin: vegetables, pickles"],
                       ["6 PM", "Smith & Smith Farms: pork, lamb, chicken"]]},
             {"type": "bold_rows", "bg": "tomato", "title": "Friday", "photo": "sausage-links", "sub": "Order online",
              "rows": [["Noon", "Richardson Farms: beef, pork, eggs"],
                       ["2:30 PM", "Belle Vie Farm: duck, sausage, pâtés"]]},
             {"type": "bold_item", "bg": "forest", "photo": "farm-stand", "title": "Then pick it up",
              "lines": ["Richardson: Barton Creek or Wolf Ranch market, Saturday.",
                        "The other four sell at Texas Farmers' Market. Confirm Bell or Mueller when you order."]}],
         caption="Five farms that take orders before the weekend.\n\nThursday: Munkebo by noon, Bernhardt's by 5 PM, Smith & Smith "
                 "by 6 PM. Friday: Richardson by noon, Belle Vie by 2:30 PM.\n\nOrder first and your eggs are waiting for you.",
         cta="Do you preorder, or take your chances?",
         first_comment="Sources: Texas Farmers' Market vendor pages and Richardson Farms order form, checked Jan 1, 2027.",
         claims=[claim("cutoffs", "Farm preorder cutoffs", "general", RICHARDSON,
                       vendor("munkebo-farm", "Preorder by text by Thursday noon; 80 acres in Manor"),
                       vendor("bernhardts-farm", "Preorder by text by Thursday 5pm; Elgin", "mueller-market-vendors"),
                       vendor("smith-and-smith-farms", "Preorder by Thursday 6pm; Burlington"),
                       vendor("belle-vie-farm", "Preorder online by Friday 2:30pm; Thrall"))])

    # ------------------------------------------------------------------ Wed Jan 6
    reel(id="n09-gym-fridge", day=35, subject="guerrilla-grocers", cta_keyword="MEAT",
         topic="The Austin grocery pickup that's inside a gym",
         hooks=[H("local", "There's a grocery store in Austin inside a jiu-jitsu gym.", "Austin's grocery store is in a gym"),
                H("question", "Would you buy your steak at a gym?", "Steak from a gym fridge?"),
                H("number", "A quarter cow costs $1,250.", "A quarter cow: $1,250")],
         chosen_hook=0,
         beats=[
             {"kind": "hook", "bg": "sky", "text": "These groceries are inside a gym", "photo": "open-fridge",
              "say": "You can buy local beef in Austin... from a fridge inside a jiu-jitsu gym. I'm not kidding."},
             {"kind": "rows", "bg": "butter", "text": "How it works",
              "rows": [["1. Reserve", "on their site"], ["2. Walk in", "Freidrich Ln, South Austin"], ["3. Grab it", "from the fridge"]],
              "photo": "eggs-carton",
              "say": "It's called Guerrilla Grocers. You reserve online, walk in, and grab it from the fridge."},
             {"kind": "hook", "bg": "tomato", "text": "A quarter cow", "sub": "Yes, they list one.", "photo": "ribeye-raw",
              "price": "$1,250", "say": "They even list a quarter cow. Twelve hundred and fifty dollars."},
             {"kind": "rows", "bg": "forest", "text": "Open 7 days", "photo": "raw-steak", "source": "guerrillagrocers.com, Jan 1, 2027",
              "rows": [["Mon-Fri", "6 AM to 8 PM"], ["Sat-Sun", "9 AM to 2 PM"]],
              "say": "Weekdays it's open at six in the morning. Would you buy your steak at a gym?"}],
         caption="Guerrilla Grocers sells local beef, eggs and produce from fridges inside 10th Planet Austin, a jiu-jitsu gym at "
                 "4509 Freidrich Ln. Reserve online, then grab it. Mon to Fri 6 AM to 8 PM, Sat and Sun 9 to 2.\n\nA quarter cow was "
                 "listed at $1,250 on Jan 1.",
         cta="Would you buy your steak at a gym?",
         first_comment="Source: guerrillagrocers.com, checked Jan 1, 2027.",
         claims=[claim("how", "Fridges inside 10th Planet Austin, hours", "general", GUERRILLA),
                 claim("price", "Quarter cow $1,250", "price", GUERRILLA)])

    deck(id="n10-open-every-day", day=35, subject="daily-farm-stores", cta_keyword="MAP", bg="tomato",
         topic="Farm stores around Austin that are open every day",
         hooks=[H("local", "Missed the market? These farm stores are open daily", "Missed the market? Open every day:"),
                H("number", "4 farm stores open 7 days", "4 farm stores open 7 days"),
                H("question", "Need farm eggs on a Tuesday?", "Farm eggs on a Tuesday?")],
         chosen_hook=0,
         slides=[
             {"type": "bold_cover", "title": "", "sub": "4 places for local food, 7 days a week", "photos": ["eggs-carton", "raw-steak"]},
             {"type": "bold_map", "bg": "cream", "title": "Where they are",
              "pins": [{"name": "Local Pastures, N Lamar", "lat": 30.3232, "lng": -97.728, "note": "9 to 7"},
                       {"name": "Radius, E 7th", "lat": 30.2626, "lng": -97.7218, "note": "10 to 8"},
                       {"name": "Guerrilla Grocers", "lat": 30.2077, "lng": -97.751, "note": "6 to 8, wknd 9 to 2"},
                       {"name": "Coyote Creek, Elgin", "lat": 30.3613, "lng": -97.4294, "note": "9 to sunset"}]},
             {"type": "bold_rows", "bg": "butter", "title": "What they sell", "photo": "pork-chop",
              "rows": [["Local Pastures", "pork, chicken, duck, beef"], ["Radius", "Texas meat, produce, dairy"],
                       ["Guerrilla", "beef, eggs, produce"], ["Coyote Creek", "pasture-raised eggs"]]},
             {"type": "bold_item", "bg": "forest", "photo": "eggs-carton", "kicker": "GOOD TO KNOW", "title": "Two work differently",
              "lines": ["Guerrilla: reserve online first.", "Coyote Creek: no cashier. Pay the box."]}],
         caption="Four places to buy local food any day of the week: Local Pastures on N Lamar (9 to 7), Radius on E 7th (10 to 8), "
                 "Guerrilla Grocers on Freidrich Ln (reserve online) and Coyote Creek Farm's honor store in Elgin (9 to "
                 "sunset).\n\nSave it for the week you miss the market.",
         cta="Which one's on your side of town?",
         first_comment="Sources: each store's own site, checked Dec 30, 2026 to Jan 1, 2027.",
         claims=[claim("stores", "Hours and goods at four daily farm stores", "general", LOCALP, RADIUS, GUERRILLA, COYOTE)])

    # ------------------------------------------------------------------ Thu Jan 7
    reel(id="n11-since-1841", day=36, subject="boggy-creek", cta_keyword="MAP",
         topic="Boggy Creek Farm, two miles from downtown Austin",
         hooks=[H("number", "This Austin farm goes back to eighteen forty-one.", "An Austin farm since 1841"),
                H("local", "There's a working farm two miles from downtown.", "A farm 2 miles from downtown"),
                H("question", "Have you been to the farm in East Austin?", "Have you been here?")],
         chosen_hook=0,
         beats=[
             {"kind": "hook", "bg": "orange", "text": "Feeding Austin since 1841", "photo": "farm-stand",
              "say": "Texas joined the US in eighteen forty-five. This Austin farm? It says it's been feeding people since eighteen "
                     "forty-one."},
             {"kind": "map", "bg": "cream", "text": "2 miles from downtown",
              "pins": [{"name": "Boggy Creek Farm", "lat": 30.2619, "lng": -97.702, "note": "3414 Lyons Rd"}],
              "say": "It's Boggy Creek Farm. Five acres, two miles east of downtown."},
             {"kind": "rows", "bg": "forest", "text": "The farm stand", "photo": "collard-greens", "source": "boggycreekfarm.com, Jan 1, 2027",
              "rows": [["Wed to Sat", "8 AM to 1 PM"], ["Buy", "produce, eggs, meat"]],
              "say": "The stand's open Wednesday to Saturday, eight to one. Have you been?"}],
         caption="Boggy Creek Farm says it has been \"Feeding Austin Since 1841\". Five acres, two miles east of downtown, with a "
                 "walk-up farm stand Wednesday to Saturday, 8 AM to 1 PM, at 3414 Lyons Rd.",
         cta="Have you been?",
         first_comment="Source: boggycreekfarm.com, checked Jan 1, 2027. Texas joined the US Dec 29, 1845.",
         claims=[claim("farm", "Boggy Creek: since 1841, five acres, 2 miles, Wed-Sat 8-1", "general", BOGGY)])

    deck(id="n12-market-every-day", day=36, subject="market-week", cta_keyword="MAP", bg="forest",
         topic="An Austin-area farmers market for most days of the week",
         hooks=[H("number", "A farmers market for 5 days of the week", "A farmers market 5 days a week"),
                H("question", "What day do you shop?", "What day do you shop?"),
                H("local", "Austin markets by day", "Austin markets by day")],
         chosen_hook=0,
         slides=[
             {"type": "bold_cover", "title": "", "sub": "Austin area, by day. Save this one.", "photos": ["veg-crate"]},
             {"type": "bold_rows", "bg": "lilac", "title": "Midweek", "photo": "honeydew",
              "rows": [["Tue", "Sun City, Georgetown, 9 to noon"], ["Wed", "Dripping Springs, 3 to 6"], ["Wed", "Lakeway Nights, 4 to 8"],
                       ["Thu", "Steiner Ranch, 4 to 7"]]},
             {"type": "bold_rows", "bg": "orange", "title": "Saturday",
              "rows": [["9 to 1", "SFC at Toney Burger"], ["9 to 1", "Barton Creek Square"], ["9 to 1", "Bell, Cedar Park"],
                       ["8:30 to 1", "Wolf Ranch, Georgetown"], ["10 to 2", "Round Rock"]]},
             {"type": "bold_rows", "bg": "sky", "title": "Sunday",
              "rows": [["10 to 2", "Mueller"], ["10 to 2", "Lone Star, Springdale"], ["10 to 2", "Bee Cave, Galleria"],
                       ["10 to 2", "Buda City Park"], ["11 to 3", "Hutto, at the Lowe's (new)"]]}],
         caption="Farmers markets around Austin by day, Tuesday through Sunday. Monday and Friday are the gaps.\n\nHours from each "
                 "market's own page. Bad weather can change them.",
         cta="Saturday people or Sunday people?",
         first_comment="Sources: each market's own site, checked Dec 30, 2026 to Jan 1, 2027. Wolf Ranch hours from Richardson Farms.",
         claims=[claim("hours", "Market hours by day", "general", SFC, BELL, MUELLER, LONE, LAKEWAY, DRIP, GEORGE, RICHARDSON,
                       src("https://bartoncreekfarmersmarket.org", "market_organizer", "Saturdays 9-1", "2026-12-30"),
                       src("https://wilcofarmersmarket.com", "market_organizer", "Sun City Tuesdays 9-noon", "2026-12-30"),
                       src("https://www.pennyvproductions.com/", "market_organizer", "Bee Cave Sundays 10-2", "2026-12-30"),
                       src("https://budafulfarmersmarket.com", "market_organizer", "Buda Sundays 10-2", "2026-12-30"))])

    # ------------------------------------------------------------------ Fri Jan 8
    reel(id="n13-mushroom-city", day=37, subject="mushrooms", cta_keyword="MAP",
         topic="The Austin mushroom farm that grows about 1,000 pounds a week",
         hooks=[H("number", "A thousand pounds of mushrooms a week. Inside Austin.", "1,000 lb of mushrooms a week"),
                H("local", "Austin has a mushroom farm.", "Austin has a mushroom farm"),
                H("question", "Where do these come from?", "Where do these grow?")],
         chosen_hook=0,
         beats=[
             {"kind": "hook", "bg": "lilac", "text": "1,000 lb of mushrooms a week", "photo": "oyster-mushrooms",
              "say": "Somebody in Austin is growing about a thousand pounds of mushrooms... every week."},
             {"kind": "hook", "bg": "pink", "text": "Hi-Fi Mycology", "sub": "A mushroom farm in the city", "photo": "lions-mane",
              "say": "It's Hi-Fi Mycology. The farmers market calls it the only urban mushroom farm in town."},
             {"kind": "rows", "bg": "butter", "text": "Find them this weekend", "photos": ["oyster-mushrooms", "mushrooms"],
              "rows": [["Saturday", "Bell, Cedar Park, 9 to 1"], ["Sunday", "Mueller, 10 to 2"], ["They sell", "grow kits too"]],
              "say": "Look for them at the Bell market Saturday, or Mueller on Sunday. They sell grow kits too. Would you grow "
                     "your own?"}],
         caption="Hi-Fi Mycology grows about 1,000 pounds of mushrooms a week in Austin, and Texas Farmers' Market calls it the only "
                 "urban mushroom farm in the city. They sell fresh mushrooms and grow-at-home kits.\n\nThey were on last weekend's "
                 "lists for Bell (Saturdays 9 to 1) and Mueller (Sundays 10 to 2).",
         cta="Would you grow your own?",
         first_comment="Source: Texas Farmers' Market vendor page and market lists, checked Jan 1, 2027.",
         claims=[claim("farm", "About 1,000 lb a week; only urban mushroom farm in Austin", "general", HIFI, TFM_FRESH, BELL, MUELLER)])

    deck(id="n14-meet-five-farms", day=37, subject="farm-profiles", cta_keyword="MAP", bg="pink",
         topic="Five farms behind the tables at Austin markets",
         hooks=[H("local", "Meet 5 farms at your Austin market", "Meet 5 farms at your Austin market"),
                H("number", "From half an acre to 80", "From half an acre to 80"),
                H("question", "Who grows your food?", "Who grows your food?")],
         chosen_hook=0,
         slides=[
             {"type": "bold_cover", "title": "", "sub": "One runs on half an acre. One runs on 80.", "photos": ["carrots", "raw-bacon"]},
             {"type": "bold_item", "bg": "butter", "photo": "turnips", "kicker": "LOCKHART", "title": "Emadi Acres", "tag": "1/2 ACRE",
              "lines": ["One farmer, half an acre, high tunnels for winter."]},
             {"type": "bold_item", "bg": "tomato", "photo": "raw-steak", "kicker": "MANOR", "title": "Munkebo Farm", "tag": "80 ACRES",
              "lines": ["Cattle and pigs on pasture, plus heirloom fruit and vegetables."]},
             {"type": "bold_item", "bg": "sky", "photo": "beets", "kicker": "ELGIN", "title": "Bernhardt's Farm",
              "lines": ["Calls itself zero-waste. Extra vegetables become pickles, jam and kimchi."]},
             {"type": "bold_item", "bg": "forest", "photo": "sausage-links", "kicker": "THRALL", "title": "Belle Vie Farm",
              "lines": ["Ducks, chickens and pigs, and a kitchen that makes sausage and pâtés."]},
             {"type": "bold_item", "bg": "orange", "photo": "pork-chop", "kicker": "BURLINGTON", "title": "Smith & Smith Farms",
              "lines": ["Heritage pigs, plus cows, chickens and lambs."]}],
         caption="Five farms that sell at Texas Farmers' Market: Emadi Acres (half an acre in Lockhart), Munkebo (80 acres in Manor), "
                 "Bernhardt's (zero-waste in Elgin), Belle Vie (ducks and sausage in Thrall) and Smith & Smith (heritage pigs in "
                 "Burlington).\n\nSay hi to them this weekend.",
         cta="Who's your favorite vendor?",
         first_comment="Source: Texas Farmers' Market vendor pages, checked Jan 1, 2027.",
         claims=[claim("farms", "Farm descriptions from the market's vendor pages", "general",
                       vendor("emadi-acres-farm", "Run solely by Derek Emadi, half an acre in Lockhart, high tunnels",
                              "mueller-market-vendors"),
                       vendor("munkebo-farm", "80-acre farm in Manor, pastured cattle and pigs, heirloom produce"),
                       vendor("bernhardts-farm", "Elgin, zero-waste, pickles, jam, kimchi", "mueller-market-vendors"),
                       vendor("belle-vie-farm", "Thrall, ducks, chickens, turkeys, pigs; sausages and pates"),
                       vendor("smith-and-smith-farms", "Burlington, heritage pigs, cows, chickens, turkeys, lambs"))])

    # ------------------------------------------------------------------ Sat Jan 9
    reel(id="n15-thirty-free", day=38, subject="snap-double", cta_keyword="MAP",
         topic="SNAP dollars double at Austin farmers markets",
         hooks=[H("number", "Thirty dollars of SNAP buys sixty dollars of produce here.", "$30 buys $60 of produce"),
                H("local", "Austin markets double your SNAP.", "Austin markets double SNAP"),
                H("question", "Did you know markets take SNAP?", "Markets take SNAP?")],
         chosen_hook=0,
         beats=[
             {"kind": "hook", "bg": "forest", "text": "$30 buys $60 of produce", "photo": "veg-crate",
              "say": "If you use SNAP, thirty dollars can buy sixty dollars of fruit and vegetables... at an Austin farmers market."},
             {"kind": "rows", "bg": "cream", "text": "How to do it", "photo": "carrots",
              "rows": [["1. Find", "the info or Food Access booth"], ["2. Swipe", "your Lone Star card"], ["3. Get", "up to $30 extra"]],
              "say": "Go to the food access booth first. Swipe your Lone Star card, and they match it, up to thirty dollars."},
             {"kind": "rows", "bg": "tomato", "text": "Where", "photo": "orange",
              "source": "Texas Farmers' Market and SFC, Jan 1, 2027",
              "rows": [["Mueller", "Sunday 10 to 2"], ["Bell", "Saturday 9 to 1"], ["SFC", "Saturday 9 to 1"]],
              "say": "Mueller does it on Sundays. Bell and Toney Burger, on Saturdays. Who should know about this?"}],
         caption="Austin farmers markets match SNAP dollars on fruit and vegetables, up to $30.\n\nMueller: Sundays 10 to 2, 2006 "
                 "Philomena St\nBell: Saturdays 9 to 1, 200 S Bell Blvd, Cedar Park\nSFC: Saturdays 9 to 1, 3200 Jones Rd\n\nStart at "
                 "the Food Access or info booth.",
         cta="Who needs to see this?",
         first_comment="Sources: texasfarmersmarket.org/snap-wic and sustainablefoodcenter.org, checked Jan 1, 2027.",
         claims=[claim("match", "SNAP matched up to $30 for produce at TFM and SFC markets", "general", SNAP, SFC)])

    deck(id="n16-worth-the-drive", day=38, subject="small-town-markets", cta_keyword="MAP", bg="sky",
         topic="Small-town farmers markets worth a drive from Austin",
         hooks=[H("local", "Small-town markets worth the drive", "Small-town markets worth the drive"),
                H("number", "5 market towns near Austin", "5 market towns near Austin"),
                H("question", "Up for a road trip?", "Up for a market road trip?")],
         chosen_hook=0,
         slides=[
             {"type": "bold_cover", "title": "", "sub": "5 towns, one tank of gas", "photos": ["sweet-potatoes-raw", "herbs"]},
             {"type": "bold_map", "bg": "cream", "title": "Pick a direction",
              "pins": [{"name": "Smithville", "lat": 30.0069, "lng": -97.1606, "note": "Sun 10 to 2"},
                       {"name": "Bastrop", "lat": 30.111, "lng": -97.3122, "note": "Sat 10 to 2"},
                       {"name": "San Marcos", "lat": 29.8828, "lng": -97.9408, "note": "Sat 9 to 1"},
                       {"name": "Taylor", "lat": 30.5708, "lng": -97.4096, "note": "Sat 10 to 1"},
                       {"name": "Spicewood", "lat": 30.4612, "lng": -98.1589, "note": "Sun 10 to 2"}]},
             {"type": "bold_rows", "bg": "orange", "title": "Where to go",
              "rows": [["Smithville", "Railroad Park, off Main and 1st"], ["Bastrop", "1302 Chestnut St"],
                       ["San Marcos", "the courthouse square"], ["Taylor", "Heritage Square, N Main"],
                       ["Spicewood", "23526 TX-71 W"]]}],
         caption="Five small-town farmers markets within a day trip of Austin.\n\nSaturday: Bastrop 10 to 2, San Marcos 9 to 1, "
                 "Taylor 10 to 1. Sunday: Smithville 10 to 2, Spicewood 10 to 2.\n\nMake a morning of it.",
         cta="Which town should we cover next?",
         first_comment="Sources: each market's own page, checked Dec 30, 2026 to Jan 1, 2027.",
         claims=[claim("towns", "Small-town market days and hours", "general",
                       src("https://smithvillemarket.com", "market_organizer", "Sundays 10-2 Sept-May, James H. Long Railroad Park"),
                       src("https://bastrop1832farmersmarket.com", "market_organizer", "Saturdays 10-2, 1302 Chestnut St"),
                       src("https://www.visitsanmarcos.com/things-to-do/shopping/farmers-market/", "market_organizer",
                           "Saturdays 9-1, downtown square"),
                       src("https://hsfm-market.duckdns.org/become-a-vendor", "market_organizer", "Taylor Saturdays 10-1", "2026-12-30"),
                       src("https://pedernalesfarmersmarket.com", "market_organizer", "Spicewood Sundays 10-2", "2026-12-30"))])

    # ------------------------------------------------------------------ Sun Jan 10
    reel(id="n17-private-residence", day=39, subject="cottage-food", cta_keyword="MAP",
         topic="What 'produced in a private residence' means on Texas food",
         hooks=[H("question", "Ever seen this line on a box of cookies?", "\"Produced in a private residence\""),
                H("myth", "That label isn't a warning sign.", "That label isn't a red flag"),
                H("local", "Your market cookies came from a home kitchen.", "Baked in someone's kitchen")],
         chosen_hook=0,
         beats=[
             {"kind": "hook", "bg": "pink", "text": "\"Produced in a private residence\"", "photo": "cookie-box", "size": 110,
              "say": "Ever bought cookies at a market, and seen this on the label? Produced in a private residence."},
             {"kind": "hook", "bg": "sky", "text": "Someone's own kitchen", "sub": "Texas law lets home cooks sell food.",
              "photo": "flour-sack",
              "say": "It means somebody made them at home, and Texas law makes them tell you."},
             {"kind": "rows", "bg": "butter", "text": "The home kitchen rules", "photo": "cookie-box",
              "source": "Texas DSHS, cottage food page, Jan 1, 2027",
              "rows": [["No inspection", "and the label says so"], ["Sales cap", "$150,000 a year"], ["Sold at", "markets, stands, stores"]],
              "say": "No state inspection, and the label has to say so. They can sell up to a hundred and fifty thousand dollars a "
                     "year. So... who's the best home baker in Austin?"}],
         caption="\"Produced in a private residence\" on a label means the food came from a home kitchen under Texas cottage food law. "
                 "Nobody inspects it, and the label has to say that. Home producers can sell at farmers markets, farm stands and "
                 "stores, up to $150,000 a year.",
         cta="Who's the best home baker in Austin? Tag them.",
         first_comment="Source: Texas DSHS cottage food production page, checked Jan 1, 2027.",
         claims=[claim("law", "Cottage food label line, no inspection, $150,000 cap, where sold", "general", COTTAGE)])

    deck(id="n18-new-markets-2027", day=39, subject="new-markets", cta_keyword="MAP", bg="tomato",
         topic="New farmers markets opening around Austin in early 2027",
         hooks=[H("local", "New farmers markets are opening in Austin", "Austin's getting new farmers markets"),
                H("number", "4 new farmers markets by mid-February", "4 new markets by mid-February"),
                H("question", "Is one of these near you?", "Is one of these near you?")],
         chosen_hook=0,
         slides=[
             {"type": "bold_cover", "title": "", "sub": "4 of them, and 3 are in Lowe's parking lots", "photos": ["mushrooms", "red-bell-pepper"]},
             {"type": "bold_item", "bg": "forest", "photo": "cabbage", "kicker": "OPEN NOW", "title": "Hutto",
              "lines": ["Every Sunday, 11 to 3.", "Lowe's, 201 Ed Schmidt Blvd."]},
             {"type": "bold_item", "bg": "butter", "photo": "orange", "kicker": "FROM JAN 31", "title": "South Austin",
              "lines": ["Last Sunday of the month, 11 to 3.", "They haven't announced the spot yet."]},
             {"type": "bold_item", "bg": "sky", "photo": "carrots", "kicker": "FROM FEB 7", "title": "Shoal Creek",
              "lines": ["First Sunday of the month, 11 to 3.", "Lowe's, 8000 Shoal Creek Blvd."]},
             {"type": "bold_item", "bg": "pink", "photo": "beets", "kicker": "FROM FEB 14", "title": "RR 620 North",
              "lines": ["Second Sunday of the month, 11 to 3.", "Lowe's, 13201 Ranch Rd 620 N."]}],
         caption="The people behind the Round Rock Farmers Market list four new ones for 2027. Hutto runs every Sunday from Jan 3. "
                 "South Austin starts Jan 31, Shoal Creek Feb 7 and RR 620 North Feb 14, all 11 AM to 3 PM.\n\nDates come from the "
                 "organizer's site and could move.",
         cta="Which one's near you?",
         first_comment="Source: farmergeorge.market, checked Jan 1, 2027.",
         claims=[claim("new", "Four new markets: Hutto Jan 3, South Austin Jan 31, Shoal Creek Feb 7, RR 620 Feb 14", "general", GEORGE)])
