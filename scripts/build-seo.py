#!/usr/bin/env python3
"""Keeps the search-engine and AI-search copies of the catalogue in step with js/catalogue-data.js.
Run from the site folder after you add, remove or rename a design:   python3 scripts/build-seo.py
It rewrites three things (safe to run again and again):
  1. the <noscript> design list in catalogue.html   (for crawlers that do not run JavaScript)
  2. the product list data (ItemList) in catalogue.html
  3. the design-code section at the end of llms-full.txt
"""
import json, re, html, sys
SITE = "https://missreno.com"
s = open("js/catalogue-data.js", encoding="utf8").read()
data = json.loads(s[s.index("{"):s.rindex("}") + 1])
R = data["ranges"]; total = sum(len(r["items"]) for r in R)

# 1. static design list inside <noscript>
def sec(r):
    rows = "".join('<li>%s, %s, %s</li>' % (i["code"], html.escape(i["finish"]), html.escape(i["size"])) for i in r["items"])
    return '<section><h2>%s: %s</h2><p>%s</p><ul>%s</ul></section>' % (html.escape(r["name"]), html.escape(r["type"]), html.escape(r["about"]), rows)
noscript = ('<noscript><p class="lead soft">The interactive catalogue needs JavaScript. All %d designs are listed below, and you can '
            '<a href="downloads/missreno-product-catalogue-2026.pdf">download the PDF catalogue</a>&nbsp;too.</p>%s</noscript>') % (total, "".join(sec(r) for r in R))
p = open("catalogue.html", encoding="utf8").read()
p, n = re.subn(r'<noscript><p class="lead soft">The (?:interactive )?catalogue needs JavaScript.*?</noscript>', lambda m: noscript, p, count=1, flags=re.S)
assert n == 1, "noscript block not found"

# 2. ItemList of ranges in the page's JSON-LD
items = []
for k, r in enumerate(R, 1):
    it = {"@type": "ListItem", "position": k, "item": {"@type": "ProductGroup", "name": "%s %s" % (r["name"], r["type"]),
          "description": r["about"], "url": "%s/catalogue.html#cat-%s" % (SITE, r["id"]), "brand": {"@type": "Brand", "name": r["name"]},
          "numberOfItems": len(r["items"]), "productGroupID": r["id"]}}
    items.append(it)
ilist = {"@type": "ItemList", "@id": SITE + "/catalogue.html#ranges", "name": "MissReno product ranges", "numberOfItems": len(R), "itemListElement": items}
m = re.search(r'<script type="application/ld\+json">(\{"@context":"https://schema.org","@graph":\[.*?\]\})</script>', p, re.S)
g = json.loads(m.group(1))
g["@graph"] = [x for x in g["@graph"] if x.get("@id") != ilist["@id"]] + [ilist]
for x in g["@graph"]:
    if x.get("@type") == "WebPage": x["mainEntity"] = {"@id": ilist["@id"]}
p = p[:m.start(1)] + json.dumps(g, ensure_ascii=False, separators=(",", ":")) + p[m.end(1):]
open("catalogue.html", "w", encoding="utf8").write(p)

# 3. llms-full.txt design codes
L = open("llms-full.txt", encoding="utf8").read()
L = re.split(r"\n## Design codes\b", L)[0].rstrip() + "\n"
L += "\n## Design codes (%d designs, from the 2026 product catalogue)\nPrices are not listed: ask on WhatsApp +6012 835 0133. Sizes are length x width x thickness in mm. Some designs may be out of stock.\n" % total
for r in R:
    L += "\n### %s, %s (%d designs)\n%s\n" % (r["name"], r["type"], len(r["items"]), "; ".join("%s %s %s" % (i["code"], i["finish"], i["size"].replace(" × ", "x")) for i in r["items"]))
open("llms-full.txt", "w", encoding="utf8").write(L)
print("ok:", total, "designs,", len(R), "ranges")
