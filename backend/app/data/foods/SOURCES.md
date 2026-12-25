# Food data sources

FitPlanner's system foods come from two published food composition tables. No nutrient value was typed in from memory or produced by a language model. Each food row in the database names its table in `source` and the row it came from in `source_ref`.

| Source (`source`) | `source_ref` | Foods | Used for |
|---|---|---|---|
| IFCT 2017 (ICMR-NIN) | IFCT food code, e.g. `A015` | 501 | Most foods: cereals, pulses, vegetables, fruits, dairy, meat, fish, nuts, oils, spices |
| USDA SR28 | `NDB 01116` | 15 | Everyday foods IFCT 2017 does not list: curd, toned milk, butter, oats, chia seeds, whey, soya chunks, soy milk, besan, peanut butter, tofu, breads, sugar, honey |
| FitPlanner recipe | e.g. `A015 + moisture NDB 20445` | 9 | Cooked rice, dals, chana, rajma, soya bean and oats porridge, computed from the raw food (see "Cooked dishes") |

## Citations

- Longvah T, Ananthan R, Bhaskarachary K, Venkaiah K. *Indian Food Composition Tables 2017*. National Institute of Nutrition, Indian Council of Medical Research, Hyderabad, 2017.
- U.S. Department of Agriculture, Agricultural Research Service, Nutrient Data Laboratory. *USDA National Nutrient Database for Standard Reference, Release 28*. Version current: September 2015. USDA data is in the public domain.

## How the files were made

The committed files `ifct2017.csv` (542 rows) and `usda_sr28.csv` (35 rows) are compact extracts made by `backend/scripts/extract_food_tables.py` from two npm packages:

| Package | Licence | Contents | npm integrity (sha512) |
|---|---|---|---|
| `@ifct2017/compositions@2.0.9` | MIT, © 2018-22 Subhajit Sahu | IFCT 2017 compositions, per 100 g edible portion | `ir8tb2r9k8OWAOWBDiljLuB5MD6dy4/ct+kLuNgyRGqH0PVpI+totq+NCkvP7+gX12O3qp0uPPbuHGzwgN2uLA==` |
| `fda-nutrient-database@1.0.2` | MIT, © 2016 Anthony Baker | USDA SR28 `ABBREV.txt` | `pUebhBfCDukmJtXdw7IDtEp1idF7zYWymKFw4zVyPXKY/28gy+Ob05eCnJKIlI6mHweiDXBFO1EMrrbW2YZl5A==` |

The script refuses a tarball whose hash differs, so running it again produces the same files:

```bash
npm pack @ifct2017/compositions@2.0.9 fda-nutrient-database@1.0.2
python scripts/extract_food_tables.py ifct2017-compositions-2.0.9.tgz fda-nutrient-database-1.0.2.tgz
```

Why these versions:

- The `ifct2017` packages changed their licence to AGPL-3.0 on 18 April 2025. AGPL would require publishing the source of any deployed FitPlanner server, so the last MIT release of the compositions package (2.0.9) is used instead. The IFCT values are the same.
- USDA FoodData Central (`fdc.nal.usda.gov`) was not reachable from the development environment. SR28 is the last numbered Standard Reference release; FoodData Central's "SR Legacy" data set is the final version of the same database.
- With the extracts committed, seeding needs no network access, in development or in Docker.

## Conversion rules

All values are per 100 g of edible portion. The conversions live in `build.py` and are unit-tested in `app/tests/unit/test_food_catalog.py`.

| Item | Rule |
|---|---|
| Energy (IFCT) | IFCT lists energy in kJ; kcal = kJ ÷ 4.184 |
| Carbohydrate | IFCT: available carbohydrate by difference (`choavldf`). USDA: carbohydrate by difference |
| Fibre | Total dietary fibre |
| Sugar | IFCT: free sugars. USDA: total sugars |
| Sodium, calcium, iron (IFCT) | IFCT lists grams; mg = g × 1000 |
| Local names | Hindi (`H.`) and English (`E.`) names from IFCT's local-name field become search aliases, with curated aliases such as "dahi" or "arhar" |
| Serving sizes | From USDA household weights where the same kind of food exists there: 1 large egg 50 g, 1 tbsp oil 13.5 g, 1 tbsp ghee 12.8 g, 1 cup milk 244 g. Other foods use 100 g. Atta, jowar and bajra have a "roti" serving: the flour for one roti, 30 g, a FitPlanner portion (SR28 has no chapati record) stated in each food's note. A roti's nutrients are its flour's, since cooking only drives off the dough's water |

### Oils and fats

IFCT 2017 lists no energy for the oils and fats T001 to T014. Their energy is computed from fat with the IFCT 2017 factor, 37 kJ per gram, which gives 884.3 kcal per 100 g of pure fat. Each of these foods carries a note saying so.

### Energy check

Every IFCT row's energy is compared with its own macronutrients under the IFCT 2017 factors (protein 17, fat 37, carbohydrate 17, fibre 8 kJ per gram). Rows that differ by more than 25 % and by more than 100 kJ have one of the two values wrong, so neither is used:

| Code | Food | Published kJ | kJ from macros |
|---|---|---|---|
| E033 | Lemon, juice | 153 | 35 |
| G010 | Curry leaves | 266 | 376 |
| G023 | Cloves | 781 | 1005 |
| G024 | Coriander seeds | 1125 | 1407 |
| G030 | Pippali | 906 | 1143 |
| G031 | Pepper, black | 910 | 1154 |
| J004 | Oyster mushroom, dried | 1019 | 1305 |
| N001 | Chicken, poultry, leg, skinless | 1605 | 798 |
| Q001 | Crab | 343 | 226 |

### Other rows left out

| Code | Reason |
|---|---|
| K001 | Toddy is an alcoholic drink |
| H002 to H004 | Areca nut is a known human carcinogen (IARC Group 1), not a food to plan meals with |
| D010 to D030 | Numbered brinjal cultivars; the "all varieties" row D031 is kept |
| G001 to G007 | Numbered green chilli cultivars; the "all varieties" row G008 is kept |

## Cooked dishes

The tables give raw foods; people eat cooked rice and dal. Cooking with water changes the weight, not (to a first approximation) the nutrients, so a dish's values are the raw food's nutrients spread over the cooked weight.

The cooked weight comes from conserving dry matter: the raw food's moisture is taken from its own record, and the cooked moisture from the USDA record of the same food boiled.

cooked weight = raw weight × (100 − raw moisture %) ÷ (100 − cooked moisture %)

Example: 100 g of raw milled rice (IFCT A015, 9.93 g water) cooked to the moisture of USDA 20445 (white rice, cooked, 68.44 g water) weighs 285.4 g, so cooked rice has 356.4 ÷ 2.854 = 124.9 kcal per 100 g.

| Dish | Raw food | Cooked moisture from | Cooked weight of 100 g raw |
|---|---|---|---|
| Rice, white, cooked | IFCT A015 | USDA 20445 | 285.4 g |
| Rice, brown, cooked | IFCT A013 | USDA 20037 | 305.0 g |
| Toor dal, boiled | IFCT B021 | USDA 16102 | 288.7 g |
| Moong dal, boiled | IFCT B010 | USDA 16081 | 330.0 g |
| Masoor dal, boiled | IFCT B013 | USDA 16070 | 297.4 g |
| Kala chana, boiled | IFCT B002 | USDA 16057 | 229.8 g |
| Rajma, boiled | IFCT B020 | USDA 16033 | 272.6 g |
| Soya bean, boiled | IFCT B025 | USDA 16109 | 252.4 g |
| Oats porridge, made with water | USDA 08120 | USDA 08121 | 544.0 g |

Vitamins lost in cooking are not modelled; FitPlanner reports energy, macronutrients, fibre, sugar, sodium, calcium and iron, which boiling in water changes little. Users' own recipes follow the same rule with the cooked weight they enter.

## Allergens

Allergens come from the food's identity, never from a label: paneer and ghee contain milk, atta contains gluten, prawns and crab are shellfish. Oils keep the allergen of their seed (groundnut oil: peanut; gingelly oil: sesame), because cold-pressed oils, common in India, are not refined enough to remove it. When in doubt a food is tagged: a false warning is the safer error.

## Specific mappings

- **Soya chunks** are extruded defatted soy flour, so they use USDA 16117 "Soy flour, defatted", with a note saying so.
- **Curd** uses USDA 01116 "Yogurt, plain, whole milk".
- **Toned milk** uses USDA 01079 "Milk, reduced fat, 2% milkfat" (Indian toned milk has 3 % fat).
- **Oats** carry a note that they are often processed with wheat.

## Prices

`prices.csv` holds 100 price estimates (from ₹7 for one egg to ₹3,500 for 1 kg of whey protein), labelled in the app as "FitPlanner estimate of typical Indian retail prices (December 2026)". They are rough figures for budgeting, not market data, and are always shown as estimates. Prices vary by city, shop and season, so users can set the prices they pay (`/api/v1/prices`); those replace the estimates in every cost they see. Dishes have no price of their own: their cost is the sum of their ingredients.

## Licence notices

The extracts are derived from the packages above, whose licences require this notice.

```
MIT License

Copyright (c) 2018-22 Subhajit Sahu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

```
Copyright (c) 2016 Anthony Baker

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies
of the Software, and to permit persons to whom the Software is furnished to do
so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

The IFCT 2017 tables themselves are a publication of ICMR-NIN. FitPlanner cites them for each food. Anyone deploying FitPlanner commercially should check NIN's terms for reuse of the tables.
