# ECO346 Assignment 4: Mapping food insecurity across Pakistan's districts

**Name:** Muhammad Shakir  **Registration:** FA24-BED-059  **Section:** A
**Language:** Python (pandas, geopandas, mapclassify, matplotlib)

All code is in `code/a4_food_insecurity.py`. It reads every file straight from the course repository, prints every number below, saves all figures as SVG in `figures/`, and saves the full district table in `output/district_shares.csv`.

```
pip install geopandas mapclassify matplotlib
python code/a4_food_insecurity.py
```

**Definition:** a household is food insecure if `fies_raw >= 4` (4 or more of the 8 FIES items). The 617 households with a missing `fies_raw` are left out of every share. Shares are weighted with `hhweight`.

**Focus district:** k = ((59 − 1) mod 126) + 1 = **59**, so row 59 of `pslm2019_district_codes.csv` is **Okara (code 227)**.

**Projection (all maps):** Albers equal-area conic for Pakistan (standard parallels 27°N and 35°N, central meridian 69°E), so district areas are drawn in true proportion.

---

## Question 1. District shares and the join

**1.1** Survey-weighted share of food-insecure households and number of households were computed for all **126** PSLM districts. The full table is in `output/district_shares.csv`.

**1.2** Join on `dist_code`:

| Item | Result |
|---|---|
| Map units in the district map | 133 |
| Map units that receive a value | **126** |
| Map units with no value | 7 (Gilgit-Baltistan, Azad Jammu and Kashmir, and 5 unsurveyed Balochistan districts: Panjgur, Jhal Magsi, Chagai, Zhob, Musakhel) |
| Districts with fewer than 50 households | **7** |

The 7 small districts, all in Balochistan:

| District | Households | Share food insecure (%) |
|---|---|---|
| Awaran | 46 | 58.8 |
| Duki | 37 | 19.0 |
| Gwadar | 49 | 2.1 |
| Kohlu | 44 | 2.3 |
| Lasbela | 43 | 5.5 |
| Shaheed Sikandar Abad | 37 | 13.5 |
| Sherani | 26 | 1.9 |

---

## Question 2. Two classifications, two stories

**2.1** `figures/q2_quantile_vs_fisher_jenks.svg`

![Q2 maps](figures/q2_quantile_vs_fisher_jenks.svg)

Break values (% of households food insecure; the minimum is 0.66):

| Class | Quantile | Districts | Fisher-Jenks | Districts |
|---|---|---|---|---|
| 1 | 0.7 to 6.37 | 26 | 0.7 to 7.49 | 34 |
| 2 | 6.37 to 9.72 | 25 | 7.49 to 14.80 | 44 |
| 3 | 9.72 to 14.33 | 25 | 14.80 to 23.03 | 31 |
| 4 | 14.33 to 21.06 | 25 | 23.03 to 31.97 | 12 |
| 5 | 21.06 to 58.78 | 25 | 31.97 to 58.78 | 5 |

Upper bounds: quantile **6.37, 9.72, 14.33, 21.06, 58.78**; Fisher-Jenks **7.49, 14.80, 23.03, 31.97, 58.78**.

**2.2** *Why the two maps look so different, and which one to publish for a reader who wants to know where food insecurity is severe (max 80 words):*

> _Write your answer here in your own words._

---

## Question 3. Province against district

**3.1** Weighted provincial shares (Islamabad grouped with Punjab):

| Province | % food insecure |
|---|---|
| Khyber Pakhtunkhwa | **9.0** |
| Punjab (incl. Islamabad) | **12.7** |
| Sindh | **13.8** |
| Balochistan | **20.9** |

(Pakistan overall: 12.9%)

**3.2** `figures/q3_province_vs_district.svg` (one common colour scale, 0 to 60%)

![Q3 maps](figures/q3_province_vs_district.svg)

**3.3** *What the province map hides; name at least one district the province average misrepresents (max 80 words):*

> _Write your answer here in your own words._

---

## Question 4. Focus district: Okara

**4.1**

| Item | Result |
|---|---|
| Share food insecure | **2.25%** |
| Number of households | **184** (181 with a FIES score) |
| Class, quantile (1 = lowest) | **1** |
| Class, Fisher-Jenks (1 = lowest) | **1** |

**4.2** *Is the estimate reliable enough to be coloured like every other district, and what should a reader be told (max 80 words)?*

> _Write your answer here in your own words._

---

## Question 5. Critique and redesign

**Three weaknesses of the quantile map (Chapter 7 checklist):**

1. _Weakness 1 (classification): write in your own words._
2. _Weakness 2 (sample sizes): write in your own words._
3. _Weakness 3: write in your own words._

**Redesign:** a funnel plot of every district's share against its number of households. `figures/q5_redesign_funnel_plot.svg`

![Q5 redesign](figures/q5_redesign_funnel_plot.svg)

*What the redesign shows that the original hides, and what it gives up (max 150 words):*

> _Write your answer here in your own words._
