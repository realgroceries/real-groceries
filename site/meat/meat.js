// Local meat guide data (site/meat/). Every price was read on the seller's own site on `checked`.
// Each item: price = dollars for `lb` pounds, or for a pack whose weight runs lbLo-lbHi
// (the page then estimates per lb at the middle of the range and marks it "about").
// Items sold by the pound use lb: 1 and perLb: true.
// cut: beef_ground | beef_ribeye | chicken_whole | chicken_breast | pork_chop | pork_ground | bacon
// grass: true marks plain grass-fed ground beef, the hero compares it with H-E-B grass-fed.
// status: "verified" = prices on the seller's own site | "ask" = sells local meat, no price online.
// how: walk (walk in), market (farmers market stand), preorder (order ahead, pick up), delivery.
// Sources here are seller sites only. localcutguide.com and Reddit can be leads, never data.
// To add or fix a seller: edit this list, keep src + checked honest, and run tests/test_meat_page.py.
window.RG_MEAT_CHECKED = "Dec 8, 2026";
window.RG_MEAT_CUTS = {
  beef_ground: "Ground beef",
  chicken_whole: "Whole chicken",
  chicken_breast: "Chicken breast",
  pork_chop: "Pork chops",
  pork_ground: "Ground pork",
  bacon: "Bacon",
  beef_ribeye: "Ribeye"
};
window.RG_MEAT_BASELINE = {
  store: "H-E-B (heb.com online price)", checked: "2026-12-08",
  note: "heb.com showed its default store (Victoria H-E-B plus!) to our reader. The one item we also checked at South Congress, chicken breast, was the same $4.99/lb there on Dec 4.",
  items: [
    { cut: "beef_ground", name: "H-E-B ground beef chuck, 80% lean", perLb: 6.49,
      src: "https://www.heb.com/product-detail/h-e-b-ground-beef-chuck-80-lean/371322" },
    { cut: "beef_ground", name: "H-E-B grass fed & finished ground beef, 85% lean, 1 lb", perLb: 9.99, grass: true,
      src: "https://www.heb.com/product-detail/h-e-b-grass-fed-finished-ground-beef-85-lean-1-lb/2811533" },
    { cut: "chicken_whole", name: "Mary's Free Range pasture-raised whole chicken", perLb: 3.99, grass: true,
      src: "https://heb.com/product-detail/mary-s-free-range-heirloom-pasture-raised-whole-chicken/8273507" },
    { cut: "chicken_breast", name: "H-E-B Natural boneless chicken breasts", perLb: 4.99,
      src: "https://www.heb.com/product-detail/1767797" },
    { cut: "pork_chop", name: "H-E-B boneless center loin pork chops, thick cut", perLb: 4.17,
      src: "https://heb.com/product-detail/h-e-b-boneless-center-loin-pork-chops-thick-cut/372709" },
    { cut: "pork_ground", name: "H-E-B ground pork, 80% lean", perLb: 1.99, note: "on sale, regular $2.99",
      src: "https://heb.com/product-detail/h-e-b-ground-pork/372990" }
  ]
};
window.RG_MEAT = [
  { id: "mother", name: "Mother Acres", where: "Delivery or pickup in Cedar Park", raised: "Grass-fed beef",
    status: "verified", how: ["delivery", "preorder"],
    items: [
      { cut: "beef_ground", label: "Grass-fed ground beef, 1 lb", price: 10.99, lb: 1, grass: true }
    ],
    also: "Bulk: 10 lb of 1/4 lb patties for $89.99 ($9.00/lb). There's also a pickup-only listing at ATX Iron gym, same $10.99.",
    buy: "Order online for weekly local delivery or a scheduled pickup in Cedar Park.",
    addr: "", src: "https://motheracres.com/collections/all", checked: "2026-12-08" },
  { id: "farmhouse", name: "Farmhouse Delivery", where: "Home delivery from Texas ranches", raised: "Angus and grass-fed beef, pasture-raised chicken",
    status: "verified", how: ["delivery"],
    items: [
      { cut: "beef_ground", label: "Dean & Peeler Premium Angus ground beef, 1 lb", price: 8.99, lb: 1 },
      { cut: "chicken_whole", label: "Deeply Rooted Ranch pasture-raised whole chicken", price: 8.99, lb: 1, perLb: true,
        src: "https://farmhousedelivery.com/p/shop/item/16454/pasture-raised-whole-chicken" }
    ],
    also: "Grass-fed picks: Chisholm Trail ground beef $10.99/lb (5 lb for $44.99), Peeler Farms Wagyu ground beef $12.99/lb.",
    buy: "Order online and enter your zip to see your delivery day.",
    addr: "", src: "https://farmhousedelivery.com/p/shop/addons/jumpto/ShopNav-beef-1", checked: "2026-12-08" },
  { id: "brangus", name: "Brangus Best", where: "Austin Farmers Market (online), delivered", raised: "100% grass-fed, grass-finished beef",
    status: "verified", how: ["delivery", "preorder"],
    items: [
      { cut: "beef_ground", label: "Ground beef, 1 lb", price: 13.0, lb: 1, grass: true },
      { cut: "beef_ribeye", label: "Ribeye, 2 steaks, 2.3-2.4 lb", price: 114.0, lbLo: 2.3, lbHi: 2.4 }
    ],
    also: "Beef value pack: 10 lb for $130 ($13/lb).",
    buy: "Order on Austin Farmers Market at least 7 days ahead. Delivery Tue or Thu 3-7pm, Sat 10am-2pm: free over $25, else $10. Free pickup Sundays 10am-2pm (winter hours) at Leona Botanical Cafe (Sunset Valley).",
    addr: "", src: "https://austinfarmersmarket.com/collections/brangus-best", checked: "2026-12-08" },
  { id: "shirttail", name: "Shirttail Creek Farm", where: "Preorder, pick up at Mueller market", raised: "Grass-fed beef, pastured pork and chicken",
    status: "verified", how: ["preorder", "market"],
    items: [
      { cut: "beef_ground", label: "Grassfed ground beef, 1 lb", price: 15.0, lb: 1, grass: true },
      { cut: "chicken_whole", label: "Whole chicken, 3-3.5 lb", price: 23.99, lbLo: 3, lbHi: 3.5,
        src: "https://shirttailcreekfarm.com/collections/whole-cut-up-birds-new-menu" },
      { cut: "chicken_breast", label: "Boneless breast, 1-1.25 lb pack", price: 19.99, lbLo: 1, lbHi: 1.25,
        src: "https://shirttailcreekfarm.com/collections/whole-cut-up-birds-new-menu" },
      { cut: "pork_chop", label: "Pork chop, 0.7-0.99 lb", price: 11.89, lbLo: 0.7, lbHi: 0.99,
        src: "https://shirttailcreekfarm.com/collections/chops-new-menu" },
      { cut: "pork_ground", label: "Ground pastured pork, 1 lb", price: 10.99, lb: 1,
        src: "https://shirttailcreekfarm.com/collections/ground-pork-new-menu" },
      { cut: "bacon", label: "Smoked pastured pork bacon, 1 lb", price: 17.99, lb: 1,
        src: "https://shirttailcreekfarm.com/collections/bacon-new-menu" },
      { cut: "beef_ribeye", label: "Bone-in ribeye, 0.9-1.2 lb", price: 46.99, lbLo: 0.9, lbHi: 1.2,
        src: "https://shirttailcreekfarm.com/collections/steak-new-menu" }
    ],
    also: "10 lb bundles: ground beef $129.99 ($13.00/lb), ground pork $98.91 ($9.89/lb). Their meat is also sold at Local Pastures (below).",
    buy: "Preorder on their site by Friday 3pm, pick up at Texas Farmers' Market at Mueller, Sundays 10am-2pm.",
    addr: "Mary Elizabeth Branch Park, 2006 Philomena St, Austin",
    src: "https://shirttailcreekfarm.com/collections/ground-beef-new-menu", checked: "2026-12-08" },
  { id: "bali", name: "Bali Family Farm", where: "Markets, pickup spots or delivery", raised: "Grass-finished beef, pasture-raised chicken and pork",
    status: "verified", how: ["market", "preorder", "delivery"],
    items: [
      { cut: "beef_ground", label: "PRIMAL ground beef with liver and heart, 1 lb", price: 15.0, lb: 1 },
      { cut: "chicken_whole", label: "Whole chicken, 2.5-2.9 lb", price: 21.6, lbLo: 2.5, lbHi: 2.9,
        src: "https://balifamilyfarm.com/collections/pasture-raised-chicken" },
      { cut: "chicken_breast", label: "Chicken breast, 0.8-1.0 lb", price: 14.4, lbLo: 0.8, lbHi: 1.0,
        src: "https://balifamilyfarm.com/collections/pasture-raised-chicken" },
      { cut: "pork_ground", label: "Ground pork, 1 lb", price: 11.0, lb: 1,
        src: "https://balifamilyfarm.com/collections/pasture-raised-pork" },
      { cut: "bacon", label: "Fresh pork bacon, 0.9-1.1 lb", price: 20.0, lbLo: 0.9, lbHi: 1.1,
        src: "https://balifamilyfarm.com/collections/pasture-raised-pork" },
      { cut: "beef_ribeye", label: "Boneless ribeye, 0.6-1.0 lb", price: 36.0, lbLo: 0.6, lbHi: 1.0 }
    ],
    also: "Their only plain-ish ground beef online is the PRIMAL blend (with organ meat).",
    buy: "At Barton Creek Farmers Market Saturdays 9am-1pm, and Sunday markets in Buda and Spicewood. Or order online for local delivery or one of their pickup spots.",
    addr: "Barton Creek Farmers Market, 2901 S Capital of Texas Hwy, Austin",
    src: "https://balifamilyfarm.com/collections/grassfed-grass-finished-beef", checked: "2026-12-08" },
  { id: "richardson", name: "Richardson Farms", where: "Preorder, pick up at Barton Creek or Georgetown market", raised: "Grass-fed beef, pastured pork and chicken",
    status: "verified", how: ["preorder", "walk"],
    items: [
      { cut: "beef_ground", label: "Ground beef, 1 lb", price: 15.5, lb: 1, grass: true },
      { cut: "chicken_whole", label: "Whole Freedom Ranger chicken, by the lb (birds 3-5 lb)", price: 8.5, lb: 1, perLb: true },
      { cut: "chicken_breast", label: "Chicken breasts, by the lb", price: 11.5, lb: 1, perLb: true, soldOut: true },
      { cut: "pork_chop", label: "Pork chops, by the lb (2 chops, 2-3 lb)", price: 14.5, lb: 1, perLb: true },
      { cut: "pork_ground", label: "Ground pork, 1 lb", price: 14.5, lb: 1 },
      { cut: "bacon", label: "Smoked and cured bacon, 1 lb", price: 15.5, lb: 1 },
      { cut: "beef_ribeye", label: "Boneless ribeye, by the lb", price: 35.5, lb: 1, perLb: true }
    ],
    buy: "Order by Friday noon. Pick up Saturday before noon at Barton Creek Farmers Market (Austin) or Wolf Ranch Farmers Market (Georgetown), or at the farm store in Rockdale, open daily 8am-5pm.",
    addr: "Barton Creek Farmers Market, 2901 S Capital of Texas Hwy, Austin",
    src: "https://www.richardsonfarms.com/order-form", checked: "2026-12-08" },
  { id: "coyote", name: "Coyote Creek Farm", where: "Order online, pick up at the farm in Elgin", raised: "Pasture-raised chicken",
    status: "verified", how: ["preorder"],
    items: [
      { cut: "chicken_whole", label: "Frozen whole chicken, 4-5 lb", price: 25.0, lbLo: 4, lbHi: 5 },
      { cut: "chicken_breast", label: "Chicken breast, 2 ct, 1.5-2.0 lb", price: 16.0, lbLo: 1.5, lbHi: 2.0 }
    ],
    also: "Ground chicken $16/lb, chicken liver $8/lb, wings $8 on sale.",
    buy: "Order on their online shop by Wednesday 6pm for free Friday pickup at the farm.",
    addr: "13817 Klaus Ln, Elgin, TX 78621",
    src: "https://coyotecreekfarm.com/collections/all", checked: "2026-12-08" },

  { id: "localpastures", name: "Local Pastures", where: "Farm stores on Oltorf and North Lamar", raised: "Beef and chicken from Shirttail Creek, pork and chicken from Belle Vie",
    status: "ask", how: ["walk", "delivery"], items: [],
    buy: "Walk in. Oltorf: Mon-Fri 11am-6pm, Sat-Sun 10am-4pm. North Lamar: every day 9am-7pm. Or order online for curbside pickup or delivery.",
    addr: "1301 W Oltorf St, Austin, TX 78704",
    src: "https://localpastures.farm", checked: "2026-12-08" },
  { id: "radius", name: "Radius Butcher & Grocery", where: "Whole-animal butcher, East 7th", raised: "Texas meat from local farms",
    status: "ask", how: ["walk"], items: [],
    buy: "Walk in, open every day 10am-8pm.",
    addr: "1912 E 7th St, Austin, TX 78702",
    src: "https://www.eatradius.com", checked: "2026-12-08" },
  { id: "amberoaks", name: "Amber Oaks Ranch", where: "Markets in Elgin, Taylor, Cedar Park, Pflugerville and the Domain", raised: "Beef, pork, chicken and lamb",
    status: "ask", how: ["market", "preorder"], items: [],
    buy: "Ground beef and pork sausage are always on hand. Elgin market Thu 4-7pm, Taylor Sat 10am-1pm, Lakeline (Cedar Park) Sat 9am-1pm. Preorder pickups: Pflugerville Tue 5-6pm, the Domain first Sunday noon-1pm.",
    addr: "",
    src: "https://www.amberoaksranch.com/farmers-markets", checked: "2026-12-08" },
  { id: "smith", name: "Smith & Smith Farms", where: "Bell and Mueller markets", raised: "Beef, pork, chicken, turkey and lamb",
    status: "ask", how: ["market", "preorder"], items: [],
    buy: "At Texas Farmers' Market at Bell (Sat 9am-1pm) and Mueller (Sun 10am-2pm). Preorder by text, 254-721-0202, by Thursday 6pm.",
    addr: "200 S Bell Blvd, Cedar Park, TX 78613",
    src: "https://texasfarmersmarket.org/bell-vendors/smith-and-smith-farms", checked: "2026-12-08" }
];
