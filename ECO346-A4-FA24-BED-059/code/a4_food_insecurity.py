"""
ECO346 Assignment 4 - Mapping food insecurity across Pakistan's districts
Muhammad Shakir, FA24-BED-059

Run from anywhere:  python code/a4_food_insecurity.py
Needs: pandas, geopandas, mapclassify, matplotlib, numpy
       (pip install geopandas mapclassify matplotlib)

Every file is read straight from the course GitHub repository.
All figures are saved as SVG in figures/, the district table in output/.
All numbers asked in the assignment are printed in the console.
"""

from pathlib import Path

import geopandas as gpd
import mapclassify
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# ---------------------------------------------------------------------------
# 0. Setup
# ---------------------------------------------------------------------------
BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
OUT = ROOT / "output"
FIG.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

REG_NO = 59                         # last three digits of FA24-BED-059
SOURCE = "Source: PSLM 2019-20 household survey, Pakistan Bureau of Statistics"
VAR = "Food-insecure households (4 or more of 8 FIES items), 2019-20"
UNIT = "% of households"
GRAY = "#c8c8c8"
PALETTE = "YlOrRd"
SMALL_N = 50

# Albers equal-area conic centred on Pakistan: district areas are drawn in true
# proportion, which matters for a choropleth (the lesson of Assignment 3)
PAK_ALBERS = "+proj=aea +lat_1=27 +lat_2=35 +lat_0=30 +lon_0=69 +datum=WGS84 +units=m +no_defs"
PROJ_NOTE = "Projection: Albers equal-area conic for Pakistan (standard parallels 27N, 35N; centre 69E)"

plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["font.family"] = "DejaVu Sans"

districts_map = gpd.read_file(BASE + "geo/pak_districts_pslm2019.gpkg")      # 133 map units
hh = pd.read_csv(BASE + "pslm_hh_subset.csv").copy()                         # households
codes = pd.read_csv(BASE + "geo/pslm2019_district_codes.csv")                 # 126 districts

districts_map["dist_code"] = districts_map["dist_code"].astype("Int64")
districts_map = districts_map.to_crs(PAK_ALBERS)


def weighted_share(df):
    """Survey-weighted % of households that are food insecure."""
    return 100 * np.average(df["food_insecure"], weights=df["hhweight"])


# A household is food insecure if it reports 4+ of the 8 FIES items.
# Households with a missing fies_raw are left out of every share.
hh["food_insecure"] = (hh["fies_raw"] >= 4).astype(float)
valid = hh[hh["fies_raw"].notna()].copy()


# ---------------------------------------------------------------------------
# Question 1. District shares and the join
# ---------------------------------------------------------------------------
print("=" * 70)
print("QUESTION 1")
print("=" * 70)

dist = pd.DataFrame({
    "share": valid.groupby("dist_code").apply(weighted_share, include_groups=False),
    "n_households": hh.groupby("dist_code").size(),          # all households in the file
    "n_with_fies": valid.groupby("dist_code").size(),         # households used in the share
}).reset_index()
dist = codes[["dist_code", "pslm_name"]].merge(dist, on="dist_code", how="left")
dist["small_sample"] = dist["n_households"] < SMALL_N

print(f"1.1  Districts with a share: {dist['share'].notna().sum()} of {len(codes)}")
print(f"     Households in the file: {len(hh)}; with a FIES score: {len(valid)}; "
      f"missing FIES (dropped from shares): {hh['fies_raw'].isna().sum()}")

geo = districts_map.merge(dist, on="dist_code", how="left")
print(f"1.2  Map units: {len(geo)}; map units that receive a value: {geo['share'].notna().sum()}")
print(f"     Map units with no value (not surveyed): "
      f"{', '.join(geo.loc[geo['share'].isna(), 'district'])}")
print(f"     Districts with fewer than {SMALL_N} households: {int(dist['small_sample'].sum())}")
for _, r in dist[dist["small_sample"]].iterrows():
    print(f"       - {r['pslm_name'].title():<24} {r['n_households']:>3} households, share {r['share']:.1f}%")


# ---------------------------------------------------------------------------
# Question 2. Two classifications, two stories
# ---------------------------------------------------------------------------
print("=" * 70)
print("QUESTION 2")
print("=" * 70)

quant = mapclassify.Quantiles(dist["share"], k=5)
jenks = mapclassify.FisherJenks(dist["share"], k=5)
dist["class_quantile"] = quant.yb + 1          # 1 = lowest
dist["class_jenks"] = jenks.yb + 1
geo = geo.merge(dist[["dist_code", "class_quantile", "class_jenks"]], on="dist_code", how="left")

low = dist["share"].min()
for name, scheme in [("Quantile", quant), ("Fisher-Jenks", jenks)]:
    edges = [low] + list(scheme.bins)
    print(f"2.1  {name} upper bounds: " + ", ".join(f"{b:.2f}" for b in scheme.bins))
    print("     classes: " + " | ".join(f"{edges[i]:.1f}-{edges[i + 1]:.1f} (n={c})"
                                       for i, c in enumerate(scheme.counts)))


def class_labels(scheme):
    edges = [low] + list(scheme.bins)
    return [f"{edges[i]:.1f} to {edges[i + 1]:.1f}" for i in range(len(scheme.bins))]


def draw_not_surveyed(ax, g):
    """Gray for GB, AJK and the five unsurveyed Balochistan districts, with labels."""
    ns = g[g["share"].isna()]
    ns.plot(ax=ax, color=GRAY, edgecolor="white", linewidth=0.4)
    # (x, y) text offset in points; AJK is thin, so its label sits outside with an arrow
    offsets = {"Gilgit-Baltistan": (0, 0), "Chagai": (0, 0), "Azad Jammu and Kashmir": (45, -12)}
    for name, off in offsets.items():
        p = ns[ns["district"] == name].representative_point()
        if len(p):
            arrow = dict(arrowstyle="-", color="#555", lw=0.6) if off != (0, 0) else None
            ax.annotate("not surveyed", (p.x.iloc[0], p.y.iloc[0]), xytext=off,
                        textcoords="offset points", ha="center", va="center",
                        fontsize=7, color="#333", style="italic", arrowprops=arrow)


def mark_small(ax, g):
    """White dot on every district with fewer than 50 households."""
    pts = g[g["small_sample"] == True].representative_point()
    ax.scatter(pts.x, pts.y, s=22, facecolor="white", edgecolor="black", linewidth=0.8, zorder=5)


def classed_district_map(ax, g, class_col, labels, subtitle):
    colors = plt.get_cmap(PALETTE)(np.linspace(0.15, 0.95, 5))
    draw_not_surveyed(ax, g)
    for i in range(5):
        g[g[class_col] == i + 1].plot(ax=ax, color=colors[i], edgecolor="white", linewidth=0.3)
    mark_small(ax, g)
    handles = [Patch(facecolor=c, edgecolor="#777", label=l) for c, l in zip(colors, labels)]
    handles += [Patch(facecolor=GRAY, edgecolor="#777", label="not surveyed"),
                Line2D([], [], marker="o", linestyle="", markerfacecolor="white",
                       markeredgecolor="black", label=f"fewer than {SMALL_N} households")]
    ax.legend(handles=handles, title=f"{UNIT}\nfood insecure", loc="lower right",
              frameon=False, fontsize=8.5, title_fontsize=9)
    ax.set_title(subtitle, fontsize=11.5)
    ax.set_axis_off()


fig, axes = plt.subplots(1, 2, figsize=(15, 8.2))
classed_district_map(axes[0], geo, "class_quantile", class_labels(quant),
                     "Quantile breaks (5 classes, about 25 districts each)")
classed_district_map(axes[1], geo, "class_jenks", class_labels(jenks),
                     "Fisher-Jenks breaks (5 classes, natural gaps)")
fig.suptitle(f"{VAR}, by district: same data, two classifications\n{SOURCE}",
             fontsize=13, x=0.01, ha="left")
fig.text(0.01, 0.01, f"{PROJ_NOTE}. Same five-colour palette in both maps. "
         "126 surveyed districts.", fontsize=8.5, color="#444")
fig.tight_layout(rect=[0, 0.02, 1, 0.94])
fig.savefig(FIG / "q2_quantile_vs_fisher_jenks.svg")
plt.close(fig)


# ---------------------------------------------------------------------------
# Question 3. Province against district
# ---------------------------------------------------------------------------
print("=" * 70)
print("QUESTION 3")
print("=" * 70)

PROV_NAMES = {1: "Khyber Pakhtunkhwa", 2: "Punjab (incl. Islamabad)", 3: "Sindh", 4: "Balochistan"}
prov_lookup = districts_map.dropna(subset=["dist_code"])[["dist_code", "pslm_prov"]]
valid_p = valid.merge(prov_lookup, on="dist_code", how="left")   # Islamabad has pslm_prov = 2
prov = valid_p.groupby("pslm_prov").apply(weighted_share, include_groups=False).rename("share")
prov = prov.reset_index()
prov["province"] = prov["pslm_prov"].astype(int).map(PROV_NAMES)
print("3.1  Weighted provincial shares (% food insecure):")
for _, r in prov.iterrows():
    print(f"       {r['province']:<26} {r['share']:.1f}")
print(f"     Pakistan (all surveyed households): {weighted_share(valid):.1f}")

prov_geo = districts_map.dropna(subset=["pslm_prov"]).dissolve(by="pslm_prov").reset_index()
prov_geo = prov_geo[["pslm_prov", "geometry"]].merge(prov, on="pslm_prov")
not_surveyed = geo[geo["share"].isna()]

# districts that the provincial average misrepresents the most
dist_p = dist.merge(prov_lookup, on="dist_code").merge(prov[["pslm_prov", "share"]],
                                                       on="pslm_prov", suffixes=("", "_prov"))
dist_p["gap"] = dist_p["share"] - dist_p["share_prov"]
print("     Districts furthest from their province average:")
for _, r in dist_p.reindex(dist_p["gap"].abs().sort_values(ascending=False).index).head(8).iterrows():
    print(f"       {r['pslm_name'].title():<22} {r['share']:5.1f}% vs province {r['share_prov']:.1f}% "
          f"({r['gap']:+.1f} pp, {r['n_households']} households)")

# 3.2 Province map beside district map, one common colour scale
norm = Normalize(vmin=0, vmax=60)
cmap = plt.get_cmap(PALETTE)
fig, axes = plt.subplots(1, 2, figsize=(15, 8.2))
for ax, g, ttl in [(axes[0], prov_geo, "Province averages (4 provinces)"),
                   (axes[1], geo[geo["share"].notna()], "Districts (126)")]:
    draw_not_surveyed(ax, geo)
    g.plot(ax=ax, column="share", cmap=cmap, norm=norm, edgecolor="white",
           linewidth=0.8 if ax is axes[0] else 0.3)
    ax.set_title(ttl, fontsize=11.5)
    ax.set_axis_off()
for _, r in prov_geo.iterrows():
    p = r.geometry.representative_point()
    axes[0].annotate(f"{r['province'].split(' (')[0]}\n{r['share']:.1f}%", (p.x, p.y),
                     ha="center", va="center", fontsize=8.5, weight="bold")
mark_small(axes[1], geo)
sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
cbar = fig.colorbar(sm, ax=axes, orientation="horizontal", fraction=0.035, pad=0.04, aspect=45)
cbar.set_label(f"{UNIT} food insecure (same scale in both maps)")
axes[1].legend(handles=[Patch(facecolor=GRAY, edgecolor="#777", label="not surveyed"),
                        Line2D([], [], marker="o", linestyle="", markerfacecolor="white",
                               markeredgecolor="black", label=f"fewer than {SMALL_N} households")],
               loc="lower right", frameon=False, fontsize=8.5)
fig.suptitle(f"{VAR}: province vs district\n{SOURCE}", fontsize=13, x=0.01, ha="left")
fig.text(0.01, 0.01, f"{PROJ_NOTE}. Islamabad is grouped with Punjab.", fontsize=8.5, color="#444")
fig.savefig(FIG / "q3_province_vs_district.svg", bbox_inches="tight")
plt.close(fig)


# ---------------------------------------------------------------------------
# Question 4. Focus district
# ---------------------------------------------------------------------------
print("=" * 70)
print("QUESTION 4")
print("=" * 70)

k4 = ((REG_NO - 1) % 126) + 1
focus_code = codes.iloc[k4 - 1]["dist_code"]
f = dist[dist["dist_code"] == focus_code].iloc[0]
fv = valid[valid["dist_code"] == focus_code]
p = f["share"] / 100
se = np.sqrt(p * (1 - p) / f["n_with_fies"])          # simple standard error
print(f"4.1  k = {k4} -> focus district: {f['pslm_name'].title()} (code {focus_code})")
print(f"     Share food insecure: {f['share']:.2f}%")
print(f"     Households in the file: {f['n_households']} ({f['n_with_fies']} with a FIES score)")
print(f"     Class (1 = lowest): quantile {f['class_quantile']}, Fisher-Jenks {f['class_jenks']}")
print(f"     Unweighted count of food-insecure households: {int(fv['food_insecure'].sum())}")
print(f"     Rough 95% interval: {max(0, 100 * (p - 1.96 * se)):.1f}% to {100 * (p + 1.96 * se):.1f}%")
print(f"     Rank: {int((dist['share'] < f['share']).sum()) + 1} of 126 (1 = lowest share)")


# ---------------------------------------------------------------------------
# Question 5. Redesign: funnel plot (share against number of households)
# ---------------------------------------------------------------------------
print("=" * 70)
print("QUESTION 5")
print("=" * 70)

p0 = weighted_share(valid) / 100
n_grid = np.linspace(15, dist["n_with_fies"].max() + 20, 400)
dist = dist.merge(prov_lookup, on="dist_code")

fig, ax = plt.subplots(figsize=(12, 7.5))
for z, ls, lab in [(1.96, "--", "95% limits"), (3.0, ":", "99.8% limits")]:
    band = z * np.sqrt(p0 * (1 - p0) / n_grid)
    ax.plot(n_grid, 100 * (p0 + band), color="#555", ls=ls, lw=1, label=lab)
    ax.plot(n_grid, 100 * np.clip(p0 - band, 0, None), color="#555", ls=ls, lw=1)
ax.axhline(100 * p0, color="black", lw=1.2, label=f"Pakistan average ({100 * p0:.1f}%)")
ax.axvline(SMALL_N, color="#999", lw=0.8)

prov_colors = {1: "#1b9e77", 2: "#7570b3", 3: "#d95f02", 4: "#e7298a"}
for code, name in PROV_NAMES.items():
    d = dist[dist["pslm_prov"] == code]
    ax.scatter(d["n_with_fies"], d["share"], s=34, color=prov_colors[code], alpha=0.85,
               edgecolor="white", linewidth=0.5, label=name, zorder=3)
ax.text(SMALL_N - 3, 45, f"fewer than {SMALL_N}\nhouseholds:\n{int(dist['small_sample'].sum())} districts",
        fontsize=8, color="#666", ha="right")

# label the extremes, the biggest samples and the focus district
to_label = list(dist.nlargest(6, "share")["dist_code"]) + list(dist.nlargest(3, "n_with_fies")["dist_code"])
to_label += list(dist.nsmallest(1, "share")["dist_code"]) + [focus_code]
nudge = {"layyah": (6, -11), "sherani": (-2, 9)}
for _, r in dist[dist["dist_code"].isin(set(to_label))].iterrows():
    txt = r["pslm_name"].title() + (" (focus)" if r["dist_code"] == focus_code else "")
    ax.annotate(txt, (r["n_with_fies"], r["share"]), xytext=nudge.get(r["pslm_name"], (5, 3)),
                textcoords="offset points", fontsize=8,
                ha="center" if r["pslm_name"] == "sherani" else "left",
                weight="bold" if r["dist_code"] == focus_code else "normal")

ax.set_xlabel("Households with a FIES score in the district (sample size)")
ax.set_ylabel(f"{UNIT} food insecure")
ax.set_xlim(0, n_grid.max())
ax.set_ylim(0, 65)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, fontsize=8.5, loc="upper right", ncol=1)
ax.set_title("Food insecurity by district, 2019-20: how much can each estimate be trusted?\n"
             f"{SOURCE}", fontsize=12.5, loc="left")
fig.text(0.01, 0.01, "Each dot is one of the 126 districts. Dashed and dotted lines: range where a "
         "district would fall by chance alone if its true share equalled the national average "
         "(simple random-sampling formula; clustering makes real uncertainty somewhat wider).",
         fontsize=8, color="#444", wrap=True)
fig.tight_layout(rect=[0, 0.04, 1, 1])
fig.savefig(FIG / "q5_redesign_funnel_plot.svg")
plt.close(fig)

# Numbers that help with the Q5 text
upper95 = 100 * (p0 + 1.96 * np.sqrt(p0 * (1 - p0) / dist["n_with_fies"]))
lower95 = 100 * (p0 - 1.96 * np.sqrt(p0 * (1 - p0) / dist["n_with_fies"]))
print(f"Districts above the 95% upper limit: {int((dist['share'] > upper95).sum())}")
print(f"Districts below the 95% lower limit: {int((dist['share'] < lower95).sum())}")
print(f"Districts inside the 95% funnel:     {int(((dist['share'] <= upper95) & (dist['share'] >= lower95)).sum())}")

dist.sort_values("dist_code").to_csv(OUT / "district_shares.csv", index=False, float_format="%.3f")
print("\nFigures saved in:", FIG)
print("District table saved in:", OUT / "district_shares.csv")
