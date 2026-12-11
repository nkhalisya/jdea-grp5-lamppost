import lamp_posts as lp
import crime_rates as cr
import pandas as pd

# 6. Merge Lamppost Counts and 3-Year Crime Data into one clean table
merged_df = pd.merge(
    lp.grouped_lampposts, cr.grouped_crime, on="PLN_AREA_N", how="inner"
)

merged_df = merged_df.sort_values(by="avg_crime_3yr", ascending=False).reset_index(drop=True)

# 7. Calculate Planning Area size in square kilometers (km²)
# Project to Singapore's SVY21 coordinate system (EPSG:3414), which measures in meters
planning_areas_svy21 = lp.planning_areas.to_crs("EPSG:3414")
planning_areas_svy21["area_km2"] = planning_areas_svy21.geometry.area / 1_000_000

# Group area by PLN_AREA_N (in case a town has multiple polygons/islands)
area_df = (
    planning_areas_svy21.groupby("PLN_AREA_N")["area_km2"]
    .sum()
    .reset_index()
)

# 8. Merge area_km2 into your dataset and compute density metrics
final_df = pd.merge(merged_df, area_df, on="PLN_AREA_N", how="inner")

final_df["area_km2"] = final_df["area_km2"].round(2)
final_df["lampposts_per_km2"] = (
    final_df["lamppost_count"] / final_df["area_km2"]
).round(1)
final_df["crimes_per_km2"] = (
    final_df["avg_crime_3yr"] / final_df["area_km2"]
).round(2)

# 9. Check Pearson correlation between lamppost density and crime density
corr_density = final_df["lampposts_per_km2"].corr(final_df["crimes_per_km2"])
corr_raw_crime = final_df["lampposts_per_km2"].corr(final_df["avg_crime_3yr"])

print("\n--- Final Dataset with Area Density (Sorted by Lamppost Density) ---")
final_df = (
    final_df[[
        "PLN_AREA_N",
        "area_km2",
        "lamppost_count",
        "lampposts_per_km2",
        "avg_crime_3yr",
        "crimes_per_km2",
    ]]
    .sort_values(by="lampposts_per_km2", ascending=False)
    .reset_index(drop=True)
)
print(final_df)

print(f"\nCorrelation (Lampposts/km² vs. Crimes/km²): {corr_density:.3f}")
print(f"Correlation (Lampposts Count vs. Avg 3-Yr Crime Count): {corr_raw_crime:.3f}")

# 10. Save final cleaned dataset to CSV
final_df["Map_Location"] = final_df["PLN_AREA_N"] + ", Singapore"
final_df.to_csv("output/singapore_lamppost_crime_analysis.csv", index=False)

# 11. Export Crime Type Breakdown (for Power BI cleaning-justification chart)
crime_types_only = cr.npc_only[
    cr.npc_only["Crime_Type"] != "Total Selected Major Offences"
]

crime_breakdown = (
    crime_types_only.groupby("Crime_Type")[["2025", "2024", "2023"]]
    .sum()
    .reset_index()
)
crime_breakdown["avg_crime_3yr"] = (
    crime_breakdown[["2025", "2024", "2023"]].mean(axis=1).round(1)
)
crime_breakdown["Status"] = crime_breakdown["Crime_Type"].apply(
    lambda x: "Excluded (Indoor/Transit)"
    if x == "Outrage Of Modesty"
    else "Included (Outdoor/Property)"
)

print("\n--- Crime Type Breakdown (2023–2025) ---")
print(crime_breakdown.sort_values(by="avg_crime_3yr", ascending=False))
crime_breakdown.to_csv("output/crime_breakdown_by_type.csv", index=False)

# check
# lamp posts
print(f"\nTotal number of lamposts in final dataset: {final_df['lamppost_count'].sum()}") # 122846
print(f"{(lp.grouped_lampposts['lamppost_count'].sum() - final_df['lamppost_count'].sum())} lamp posts missing from final dataset")

missing_lampposts = lp.grouped_lampposts[~lp.grouped_lampposts["PLN_AREA_N"].isin(final_df["PLN_AREA_N"])]
print(f"\n--- {missing_lampposts['lamppost_count'].sum()} Missing Lampposts by Planning Area --- ")
print(missing_lampposts)

# crime
print(f"\nSum of 3-year crime average in final dataset: {final_df['avg_crime_3yr'].sum()}") # 229.4

# ** Merged Lamppost & 3-Year Crime Dataset (2023–2025)
merged_df.to_csv("output/testing/merged_lamp_posts_3yr_crime.csv", index=0)