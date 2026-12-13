#!/usr/bin/env python3
"""Build the KDP paperback .md files (v2) from the v2 digital sources.

- Copies the v2 .md, replaces the ## Index section with a one-recipe-per-line
  index carrying page-number placeholders ("00", replaced in pass 2 with
  space-padded 2-char numbers so line lengths never change).
- JP glossary: adds Champuru, Kaiseki, Omakase, Sunomono, Wasabi (terms that
  appear in the book but were missing from the glossary).
- Appends new appendix sections after the Toolkit (all derived from the
  book's own content): Measurement Conversions, seasonal/pantry guides,
  a filled sample-week menu, and ruled My Notes pages.
- Never touches the v2 source .md files; writes under whop/kdp/paperbacks/.

Usage: python3 build_kdp_md.py [jp_notes_pages] [sc_notes_pages]
"""
import pathlib, re, sys

V2 = pathlib.Path("./workspace")
OUT = pathlib.Path("./workspace")

JP_NOTES = int(sys.argv[1]) if len(sys.argv) > 1 else 5
SC_NOTES = int(sys.argv[2]) if len(sys.argv) > 2 else 3

# ---------------------------------------------------------------- index data
# (group, [(short name, full heading text for page lookup), ...])
JP_INDEX = [
    ("Beef", [("Beef Rolls with Burdock", "2. Beef Rolls with Burdock (Yawata-maki)"),
              ("Two-color Steak", "22. Two-color Steak")]),
    ("Chicken", [("Spicy Chicken with Peppers", "5. Spicy Chicken with Peppers"),
                 ("Grilled Chicken Skewers", "7. Grilled Chicken Skewers"),
                 ("Pan-Fried Chicken", "21. Pan-Fried Chicken")]),
    ("Clams and shellfish", [("Crispy Fried Crab", "6. Crispy Fried Crab"),
                             ("Clams in Butter", "42. Clams in Butter"),
                             ("Grilled Scallops", "43. Grilled Scallops")]),
    ("Eggs", [("Savoury Egg Custard", "8. Savoury Egg Custard"),
              ("Fried Cheese Eggs", "19. Fried Cheese Eggs")]),
    ("Fish", [("Grilled Eel", "12. Grilled Eel"),
              ("Trout Sushi", "13. Trout Sushi"),
              ("Miso Glazed Mackerel", "38. Miso Glazed Mackerel"),
              ("Simmered Sardines", "39. Simmered Sardines"),
              ("Edamame with Salmon", "47. Edamame with Salmon")]),
    ("Hot pots", [("Ishikari Salmon Hot Pot", "9. Ishikari Salmon Hot Pot (Hokkaido)"),
                  ("Wild Boar Hot Pot", "15. Wild Boar Hot Pot (Shizuoka)")]),
    ("Noodles", [("Shinshu Buckwheat Noodles", "14. Shinshu Buckwheat Noodles (Nagano)"),
                 ("Sanuki Udon", "16. Sanuki Udon (Kagawa)")]),
    ("Natto", [("Miso Soup with Natto", "10. Miso Soup with Natto (Yamagata)"),
               ("Natto and Tuna", "28. Natto and Tuna"),
               ("Natto with Plum", "36. Natto with Plum")]),
    ("Pork", [("Spring Rolls, Home Style", "3. Spring Rolls, Home Style"),
              ("Tokyo-Style Mapo Tofu", "4. Tokyo-Style Mapo Tofu")]),
    ("Potatoes", [("Cheese Potatoes", "24. Cheese Potatoes"),
                  ("Sesame Oil Potatoes", "25. Sesame Oil Potatoes"),
                  ("Fried Potato Salad", "26. Fried Potato Salad")]),
    ("Rice", [("Bamboo Leaf Rice", "1. Bamboo Leaf Rice"),
              ("Sea Bream Rice", "41. Sea Bream Rice")]),
    ("Salads", [("Bacon and Vegetable Salad", "23. Bacon and Vegetable Salad"),
                ("Japanese-Style Salad", "27. Japanese-Style Salad")]),
    ("Seafood", [("Kochi-Style Miso Bonito", "17. Kochi-Style Miso Bonito"),
                 ("Grilled Squid", "20. Grilled Squid"),
                 ("Vinegared Wakame and Squid", "40. Vinegared Wakame and Squid")]),
    ("Tofu", [("Okinawan Tofu Stir-Fry", "18. Okinawan Tofu Stir-Fry (Tofu Champuru)"),
              ("Grilled Miso Tofu", "29. Grilled Miso Tofu"),
              ("Braised Tofu Pockets", "32. Braised Tofu Pockets"),
              ("Golden and Silver Tofu", "33. Golden and Silver Tofu"),
              ("Grilled Tofu Skewers", "34. Grilled Tofu Skewers"),
              ("Butter Tofu", "35. Butter Tofu"),
              ("Steamed Tofu with Toppings", "51. Steamed Tofu with Toppings (Winter)")]),
    ("Vegetables", [("Simmered Konnyaku", "11. Simmered Konnyaku (Gunma)"),
                    ("Ginger Soy Eggplant", "30. Ginger Soy Eggplant"),
                    ("Simmered Konnyaku with Miso", "31. Simmered Konnyaku with Miso"),
                    ("Stir-Fried Wakame", "37. Stir-Fried Wakame"),
                    ("Vinegared Wakame", "44. Vinegared Wakame (Spring)"),
                    ("Radish and Cauliflower Salad", "45. Radish and Cauliflower Salad (Spring)"),
                    ("Green Beans with Pickled Mustard", "46. Green Beans with Pickled Mustard (Summer)"),
                    ("Radish and Mushroom Salad", "48. Radish and Mushroom Salad (Autumn)"),
                    ("Chrysanthemum and Wakame in Vinegar", "49. Chrysanthemum and Wakame in Vinegar (Autumn)"),
                    ("Radish with Cod Roe", "50. Radish with Cod Roe (Winter)")]),
]

SC_INDEX = [
    ("Noodles", [("Dandan Noodles", "1. Dandan Noodles"),
                 ("Yibin \"Burning\" Noodles", "2. Yibin \"Burning\" Noodles"),
                 ("Chengdu Cold Noodles", "3. Chengdu Cold Noodles"),
                 ("Sweet Water Noodles", "4. Sweet Water Noodles"),
                 ("Tofu Pudding Noodles", "5. Tofu Pudding Noodles"),
                 ("Plain Noodles with Red Oil", "6. Plain Noodles with Red Oil")]),
    ("Dumplings", [("Zhong's Red Oil Dumplings", "7. Zhong's Red Oil Dumplings"),
                   ("Chengdu Wontons in White Broth", "8. Chengdu Wontons in White Broth"),
                   ("Glass Shumai", "9. Glass Shumai"),
                   ("Steamed Pork Dumplings", "10. Steamed Pork Dumplings"),
                   ("Chicken Broth Potstickers", "11. Chicken Broth Potstickers"),
                   ("Leek Pockets", "12. Leek Pockets")]),
    ("Griddle & wok", [("Crispy Beef Pancakes", "13. Crispy Beef Pancakes"),
                       ("Spring Pancakes with Three Fillings", "14. Spring Pancakes with Three Fillings"),
                       ("Crispy Egg Cakes", "15. Crispy Egg Cakes"),
                       ("Sichuan Cold Jelly", "16. Sichuan Cold Jelly")]),
    ("Buns & rolls", [("Plain Steamed Buns", "17. Plain Steamed Buns"),
                      ("Thousand-Layer Steamed Buns", "18. Thousand-Layer Steamed Buns"),
                      ("Savoury Flower Rolls", "19. Savoury Flower Rolls"),
                      ("Rose Petal Rolls", "20. Rose Petal Rolls"),
                      ("Fresh Pork Buns", "21. Fresh Pork Buns"),
                      ("Honey Barbecue Pork Buns", "22. Honey Barbecue Pork Buns"),
                      ("Chengdu Pork-and-Soy Buns", "23. Chengdu Pork-and-Soy Buns")]),
    ("Pastry", [("Fresh Flower Cakes", "24. Fresh Flower Cakes"),
                ("Radish Puffs", "25. Radish Puffs"),
                ("Layered Crispy Pastry", "26. Layered Crispy Pastry"),
                ("Chrysanthemum Pastry", "27. Chrysanthemum Pastry"),
                ("Jade Belt Pastry", "28. Jade Belt Pastry"),
                ("Dragon Eye Pastry", "29. Dragon Eye Pastry"),
                ("Fried Dough Twists", "30. Fried Dough Twists"),
                ("Fried Dough Sticks", "31. Fried Dough Sticks"),
                ("Crispy Rice Squares", "32. Crispy Rice Squares")]),
    ("Sweet", [("Glutinous Rice Dumplings in Ginger Syrup", "33. Glutinous Rice Dumplings in Ginger Syrup"),
               ("Sweet Rice Balls", "34. Sweet Rice Balls"),
               ("Pearl Rice Balls", "35. Pearl Rice Balls"),
               ("Chilled Rice Cakes with Ice Syrup", "36. Chilled Rice Cakes with Ice Syrup"),
               ("Cool Rice Cakes", "37. Cool Rice Cakes"),
               ("Three-Ingredient Sweet Paste", "38. Three-Ingredient Sweet Paste"),
               ("Rose Sweet Potato Cakes", "39. Rose Sweet Potato Cakes"),
               ("Sweet Lotus Root Balls", "40. Sweet Lotus Root Balls"),
               ("Chilled Apricot Pudding", "43. Chilled Apricot Pudding")]),
    ("Savoury", [("Silky Tofu Pudding", "41. Silky Tofu Pudding"),
                 ("Savoury Oil Tea", "42. Savoury Oil Tea")]),
    ("Base recipes", [("Chili Oil", "Chili Oil"),
                      ("Sweet Soy Sauce", "Sweet Soy Sauce")]),
]


def render_index(groups):
    lines = ["## Index", "",
             "Every recipe in this book, with the page it starts on.",
             ""]
    for group, items in groups:
        lines.append(f"**{group}**")
        lines.append("")
        for short, _full in items:
            lines.append(f"{short} — 00")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def replace_index(text, new_index):
    # section runs from "## Index\n" to the "---" line before "## A Note on Ingredients"
    m = re.search(r"^## Index\n.*?^---\n", text, flags=re.M | re.S)
    assert m, "Index section not found"
    return text[:m.start()] + new_index + "\n---\n" + text[m.end():]


JP_APPENDIX = """
---

## Measurement Conversions

American measures are used throughout this book. Use this page when a recipe calls for something by feel, or when your measuring cups are metric.

**Volume**

- 1 cup = 16 tablespoons = 240 ml
- 1 tablespoon = 3 teaspoons = 15 ml
- 1 teaspoon = 5 ml
- 1/2 cup = 120 ml
- 1/3 cup = 80 ml
- 1/4 cup = 60 ml
- 1 fluid ounce = 2 tablespoons = 30 ml

**Weight**

- 1 ounce = 28 g
- 4 ounces = 115 g
- 8 ounces (1/2 lb) = 225 g
- 16 ounces (1 lb) = 450 g

**Oven and oil temperatures**

- 250°F = 120°C
- 300°F = 150°C
- 320°F = 160°C
- 340°F = 170°C
- 355°F = 180°C
- 375°F = 190°C
- 400°F = 200°C

**By eye, from Chapter 1**

- One egg is about 2 oz (55 g)
- One block of tofu is about 10 to 14 oz (300 to 400 g)
- One onion is about 7 oz (200 g)
- One potato is about 5 oz (150 g)
- One dried shiitake is 1/3 to 1 oz (10 to 30 g)
- One bowl of cooked rice is about 5 1/2 oz (160 g)

---

## Cooking Through the Year

Chapter 7 follows the seasons, and the rest of the book follows it. A short guide to what to cook when.

**Spring**

- Vinegared Wakame (Spring) and Radish and Cauliflower Salad (Spring) — light, vinegared dishes for the first greens of the year.
- Bamboo Leaf Rice — spring festival food, best when the leaves are fresh.

**Summer**

- Green Beans with Pickled Mustard (Summer) and Edamame with Salmon (Summer) — cool, sharp flavours for hot evenings.
- Grilled Chicken Skewers and Savoury Egg Custard — quick food for nights when nobody wants the stove on long.

**Autumn**

- Radish and Mushroom Salad (Autumn) and Chrysanthemum and Wakame in Vinegar (Autumn) — the mushroom and chrysanthemum season.
- Ishikari Salmon Hot Pot (Hokkaido) and Wild Boar Hot Pot (Shizuoka) — the regional pots come into their own as the evenings cool.

**Winter**

- Radish with Cod Roe (Winter) and Steamed Tofu with Toppings (Winter) — warming, savoury dishes for the cold months.
- Miso Soup with Natto (Yamagata) and Simmered Konnyaku (Gunma) — the pots that carry a household through winter.

---

## The Five Building Blocks at a Glance

Almost every dish in this book is built from five ingredients. Buy them once, keep them on hand, and you can improvise.

**Dashi** — the stock that underlies almost everything. Kombu and katsuobushi simmered briefly; subtle and savoury. Instant dashi granules are a perfectly acceptable shortcut and are what most Japanese home cooks actually use on a weeknight. Fresh dashi keeps for three days.

**Soy sauce** — the salt of Japanese cooking. Add it at the end, off the heat, or it loses its aroma and turns flat.

**Miso** — fermented soybean paste. White is mild and sweet, yellow is medium, red is deep and salty. Stir it in at the very end and never boil it. Miso keeps for months refrigerated.

**Sake and mirin** — cooking rice wine and sweet rice wine. Sake removes fishy odours and adds depth; mirin adds sweetness and a glossy sheen.

**Rice vinegar** — milder and sweeter than Western vinegars. It is what makes the sunomono so refreshing.

---

## A Week of Menus

One week cooked entirely from this book. Start with Chapter 2 on weeknights, save the regional pots for the weekend, and let Chapter 7 follow the season.

- **Monday** — Tokyo-Style Mapo Tofu (4) with Bamboo Leaf Rice (1)
- **Tuesday** — Grilled Chicken Skewers (7) with Ginger Soy Eggplant (30)
- **Wednesday** — Savoury Egg Custard (8) with Simmered Konnyaku (11)
- **Thursday** — Spicy Chicken with Peppers (5) with Sesame Oil Potatoes (25)
- **Friday** — Crispy Fried Crab (6) with Fried Potato Salad (26)
- **Saturday** — Ishikari Salmon Hot Pot (Hokkaido) (9) with Grilled Eel (Tokyo) (12)
- **Sunday** — Miso Soup with Natto (Yamagata) (10) with Steamed Tofu with Toppings (Winter) (51)

---

## My Notes

Ruled pages for your own notes — what you changed, what worked, what to try next time.

"""

SC_APPENDIX = """
---

## Measurement Conversions

American measures are used throughout this book. Use this page when a recipe calls for something by feel.

**Volume**

- 1 cup = 16 tablespoons = 240 ml
- 1 tablespoon = 3 teaspoons = 15 ml
- 1 teaspoon = 5 ml
- 1/2 cup = 120 ml
- 1/3 cup = 80 ml
- 1/4 cup = 60 ml
- 1 fluid ounce = 2 tablespoons = 30 ml

**Weight**

- 1 ounce = 28 g
- 4 ounces = 115 g
- 8 ounces (1/2 lb) = 225 g
- 16 ounces (1 lb) = 450 g

**Oven and oil temperatures**

- 250°F = 120°C
- 300°F = 150°C
- 340°F = 170°C
- 355°F = 180°C
- 375°F = 190°C
- 400°F = 200°C

Deep-frying in this book runs 340–375°F. Test the oil the way the recipes teach: a scrap of batter that sinks and floats slowly means the oil is ready for vegetables; one that bursts straight back up means it is ready for fish and pastry.

**By feel, from this book**

- Most doughs can be made ahead and refrigerated for a day, or frozen for a month.
- Dumplings and buns freeze beautifully — freeze them in a single layer on a tray, then bag them once hard, and cook from frozen, adding a minute or two.
- Sichuan cooks use rapeseed oil, which has a high smoke point and a slightly grassy flavour. Neutral vegetable oil works perfectly. Peanut oil is also good. Do not use olive oil.

---

## The Eight Pantry Staples at a Glance

You can make most of this book with supermarket ingredients. These eight are worth going to an Asian grocery for, and they are all shelf-stable.

**Sichuan peppercorn** — not a pepper, not a chili. A dried berry that numbs the lips and makes the mouth tingle. Buy red ones, look for a strong citrus smell, and toast them lightly before grinding. Keep in a sealed jar; ground peppercorn loses its tingle fast, so grind as you go.

**Doubanjiang** — fermented broad bean paste from Pixian, the soul of Sichuan cooking. Salty, fermented, deep red. A spoonful transforms a pot of oil. Keep refrigerated after opening; it lasts for months.

**Chili oil** — the red oil that floats on top of almost everything. Make your own (see The Two Base Recipes) and always use it with its sediment — the sediment is where the flavour is. Keeps up to 3 months at room temperature in a sealed jar, or longer refrigerated.

**Sweet soy sauce** — a thickened, sweetened soy sauce used as a base for noodle bowls. Easy to make at home: soy sauce, sugar, and a few whole spices simmered until syrupy. Keeps 6 months refrigerated.

**Yacai** — pickled mustard greens, chopped fine. The crunchy, savoury counterpoint in Dandan noodles. Salted mustard greens or rinsed capers are a workable stand-in.

**Rice flour** — for the rice-based cakes and the dusting that keeps wrappers from sticking. Do not substitute regular rice flour for glutinous rice flour, or the other way round — they behave completely differently.

**Dried shrimp** — a small amount adds enormous depth to broths and fillings. Store in a sealed jar in a cool cupboard.

**Rice vinegar** — milder and slightly sweet compared with white vinegar. The splash of acid that keeps rich, oily dishes in balance.

---

## My Notes

Ruled pages for your own notes — what you changed, what worked, what to try next time.

"""

JP_GLOSSARY_ADD = {
    "Champuru": "**Champuru** — Okinawan stir-fry, usually with tofu, vegetables, and egg. Tofu Champuru is the island's home dish.",
    "Kaiseki": "**Kaiseki** — The elaborate multi-course formal meal. The opposite of the home cooking in this book.",
    "Omakase": "**Omakase** — Eating at a counter where the chef decides the menu. The opposite of the home cooking in this book.",
    "Sunomono": "**Sunomono** — Vinegared dishes, light and refreshing. Rice vinegar is what makes them work.",
    "Wasabi": "**Wasabi** — Japanese horseradish, hot and pungent. Served with noodles and sushi; a little goes a long way.",
}


def add_glossary_terms(text, terms):
    # glossary entries are "**Term** — ..." paragraphs in alphabetical order
    lines = text.split("\n")
    out = []
    inserted = set()
    for ln in lines:
        m = re.match(r"^\*\*([A-Za-z ]+)\*\* — ", ln)
        if m:
            cur = m.group(1)
            for term in sorted(terms):
                if term not in inserted and term < cur:
                    out.append(terms[term])
                    out.append("")
                    inserted.add(term)
        out.append(ln)
    for term in sorted(terms):
        if term not in inserted:
            out.append(terms[term])
            out.append("")
            inserted.add(term)
    assert len(inserted) == len(terms), f"glossary insert failed: {inserted} vs {set(terms)}"
    return "\n".join(out)


def build(src_name, dst_name, index_groups, appendix, notes_pages, glossary_add=None):
    src = (V2 / src_name).read_text()
    # sanity: v2 source must be untouched by us (we only read it)
    text = replace_index(src, render_index(index_groups))
    if glossary_add:
        text = add_glossary_terms(text, glossary_add)
    text = text.rstrip() + "\n"
    text += appendix
    for _ in range(notes_pages):
        text += ":::notes 22\n\n"
    dst = OUT / dst_name
    dst.write_text(text)
    n_recipes = sum(len(items) for _g, items in index_groups)
    print(f"wrote {dst} ({n_recipes} index entries, {notes_pages} notes pages)")


if __name__ == "__main__":
    build("japanese-home-cooking-v2.md", "japanese-home-cooking-kdp.md",
          JP_INDEX, JP_APPENDIX, JP_NOTES, JP_GLOSSARY_ADD)
    build("sichuan-street-kitchen-v2.md", "sichuan-street-kitchen-kdp.md",
          SC_INDEX, SC_APPENDIX, SC_NOTES)
