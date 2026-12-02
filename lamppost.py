# pip install geopandas pandas shapely requests 
# run in terminal
import json
import geopandas as gpd
import pandas as pd
import requests
from shapely.geometry import Point
          
lpdataset_id = "d_ca109de3e83efdd9a10bc5f3dda70a98"
lpurl = "https://api-open.data.gov.sg/v1/public/api/datasets/" + lpdataset_id + "/poll-download"
        
response = requests.get(lpurl)
json_data = response.json()
if json_data['code'] != 0:
    print(json_data['errMsg'])
    exit(1)

lpurl = json_data['data']['url']
response = requests.get(lpurl)
data = response.json()
data_features = data['features']

# --- Convert Coordinates to Map Points ---
points = []
for feature in data_features:
    coords = feature["geometry"]["coordinates"]
    points.append(Point(coords[0], coords[1])) # longitude, latitude

lamppost_gdf = gpd.GeoDataFrame(geometry=points, crs="EPSG:4326")

# --- Load Singapore Planning Areas Map ---
planning_areas = gpd.read_file("planning_areas.geojson").to_crs("EPSG:4326")

# --- Match Each Lamppost to Its Planning Area ---
matched = gpd.sjoin(
    lamppost_gdf,
    planning_areas[["PLN_AREA_N", "geometry"]],
    how="left",
    predicate="within",
)

# --- Group and Count Lampposts by Location ---
grouped_lampposts = (
    matched.groupby("PLN_AREA_N")
    .size()
    .reset_index(name="lamppost_count")
    .sort_values(by="lamppost_count", ascending=False)
    .reset_index(drop=True) #so that the index is reset to 0,1,2,... instead of the original index values
)

# checks
print()
print(f"Total lamp posts from raw data: {len(data_features)}")                          # 126144
print(f"Total lamp posts after matching: {grouped_lampposts['lamppost_count'].sum()}")  # 126140

# 4 lamp post short
pln_area_n_null = matched[matched['PLN_AREA_N'].isna()] # "PLN_AREA_N": null
print(pln_area_n_null)

# * generate files for visibility
# ** API call lamp posts
# with open("lamp_posts_api.json", "w", encoding="utf-8") as f:
#     json.dump(data_features, f, indent=4)

# ** spatial join (sjoin) lamp posts
# matched.to_file("lamp_posts_sjoin.json", driver="GeoJSON")

# ** grouped by "PLN_AREA_N" lamp posts
# grouped_lampposts.to_json("lamp_posts_grouped.json", orient="records", indent=4)
import pandas as pd

# Replace 'crimerates.csv' with the exact name of your CSV file in VS Code
crime_rate = pd.read_csv("crimerates.csv", header=None, nrows=20)
print(crime_rate)

crime_raw = pd.read_csv("crimerates.csv", skiprows=10)

# Rename first column to 'Data Series' and clean column names (e.g., '2025.0' -> '2025')
crime_raw.columns = [str(col).replace(".0", "").strip() for col in crime_raw.columns]
crime_raw = crime_raw.rename(columns={crime_raw.columns[0]: "Data Series"})
print(crime_raw.head())

# 2. Extract Location & Crime Type from the nested rows
current_location = None
cleaned_rows = []

for _, row in crime_raw.iterrows():
    label = str(row["Data Series"]).strip()

    # Stop reading once we reach the blank lines / footnotes at the bottom of the CSV
    if label == "nan" or label.startswith("Footnotes") or label.startswith("Note"):
        break

    # Every location row has " - " in its name (e.g., "Central Police Division - Bukit Merah East NPC")
    if " - " in label:
        current_location = label
        crime_type = "Total Selected Major Offences"
    else:
        # Otherwise, this row is a specific crime under the most recent location
        crime_type = label

    # In Step 2 (inside your loop): include "2023" alongside "2025" and "2024"
    if current_location:
        cleaned_rows.append({
            "Raw_Location": current_location,
            "Crime_Type": crime_type,
            "2025": pd.to_numeric(row["2025"], errors="coerce"),
            "2024": pd.to_numeric(row["2024"], errors="coerce"),
            "2023": pd.to_numeric(row["2023"], errors="coerce"),
        })

structured_crime = pd.DataFrame(cleaned_rows)
print(structured_crime.head(10))
# 3. Keep only individual NPC rows (drops "Central Police Division - Total" rows to avoid double-counting)
npc_only = structured_crime[
    structured_crime["Raw_Location"].str.contains("NPC", case=False, na=False)
].copy()

# Roll URA sub-zones / industrial estates into their covering SPF NPC towns
ura_to_npc_town = {
    # Jurong West / Nanyang NPC jurisdiction
    "PIONEER": "JURONG WEST",
    "BOON LAY": "JURONG WEST",
    "TUAS": "JURONG WEST",
    # Woodlands West NPC jurisdiction
    "SUNGEI KADUT": "WOODLANDS",
    "LIM CHU KANG": "WOODLANDS",
    # Yishun North NPC jurisdiction
    "MANDAI": "YISHUN",
    # Choa Chu Kang NPC jurisdiction
    "TENGAH": "CHOA CHU KANG",
    # Ang Mo Kio / Sengkang jurisdiction
    "SELETAR": "SENGKANG",
    # Hougang / Paya Lebar jurisdiction
    "PAYA LEBAR": "HOUGANG",
    # Changi NPC jurisdiction
    "CHANGI BAY": "CHANGI",
    # Central Division (Bukit Merah East / Marina Bay / Rochor)
    "OUTRAM": "BUKIT MERAH",
    "MUSEUM": "ROCHOR",
    "SINGAPORE RIVER": "DOWNTOWN CORE",
    "MARINA SOUTH": "DOWNTOWN CORE",
    "MARINA EAST": "DOWNTOWN CORE",
    "STRAITS VIEW": "DOWNTOWN CORE",
    # Tanglin / Newton / Novena / River Valley (Tanglin Division)
    "NOVENA": "TOA PAYOH",
    "NEWTON": "ORCHARD",
    "RIVER VALLEY": "ORCHARD",
    "TANGLIN": "BUKIT TIMAH",
}

planning_areas["PLN_AREA_N"] = planning_areas["PLN_AREA_N"].replace(ura_to_npc_town)

# 4. Map NPC names to URA Planning Area names
npc_mapping = {
    "ANG MO KIO NORTH": "ANG MO KIO",
    "ANG MO KIO SOUTH": "ANG MO KIO",
    "BEDOK NORTH": "BEDOK",
    "BEDOK SOUTH": "BEDOK",
    "BUKIT MERAH EAST": "BUKIT MERAH",
    "BUKIT MERAH WEST": "BUKIT MERAH",
    "NANYANG": "JURONG WEST",
    "WOODLANDS EAST": "WOODLANDS",
    "WOODLANDS WEST": "WOODLANDS",
    "YISHUN NORTH": "YISHUN",
    "YISHUN SOUTH": "YISHUN",
    "KAMPONG JAVA": "KALLANG",
    "MARINA BAY": "DOWNTOWN CORE",
    "WOODLEIGH": "TOA PAYOH",  # <-- Added Woodleigh NPC -> Toa Payoh
}


def map_to_planning_area(raw_loc):
    # Takes "Central Police Division - Bukit Merah East NPC" -> "BUKIT MERAH EAST"
    npc_part = raw_loc.split(" - ")[-1].upper().replace(" NPC", "").strip()
    # Converts "BUKIT MERAH EAST" -> "BUKIT MERAH" (or keeps single-town names like "TAMPINES" as-is)
    return npc_mapping.get(npc_part, npc_part)

npc_only["PLN_AREA_N"] = npc_only["Raw_Location"].apply(map_to_planning_area)

# Remove 'UNKNOWN' NPC rows since they don't belong to any map location
npc_only = npc_only[npc_only["PLN_AREA_N"] != "UNKNOWN"]

# Check all unique Planning Area names we just created!
print(sorted(npc_only["PLN_AREA_N"].unique()))

# 5. Exclude 'Total Selected Major Offences' and 'Outrage Of Modesty'
# Keep only the 4 property/outdoor crimes: Robbery, Housebreaking, Snatch Theft, Theft Of Motor Vehicle
outdoor_crimes = npc_only[
    ~npc_only["Crime_Type"].isin([
        "Total Selected Major Offences",
        "Outrage Of Modesty",
    ])
]

grouped_crime = (
    outdoor_crimes.groupby("PLN_AREA_N")[["2025", "2024", "2023"]]
    .sum()
    .reset_index()
)

# Calculate the 3-year annual average crime count per Planning Area
grouped_crime["avg_crime_3yr"] = (
    grouped_crime[["2025", "2024", "2023"]].mean(axis=1).round(1)
)

# 6. Merge Lamppost Counts and 3-Year Crime Data into one clean table
merged_df = pd.merge(
    grouped_lampposts, grouped_crime, on="PLN_AREA_N", how="inner"
)

print("\n--- Merged Lamppost & 3-Year Crime Dataset (2023–2025) ---")
print(merged_df.sort_values(by="avg_crime_3yr", ascending=False).reset_index(drop=True))

# 7. Calculate Planning Area size in square kilometers (km²)
# Project to Singapore's SVY21 coordinate system (EPSG:3414), which measures in meters
planning_areas_svy21 = planning_areas.to_crs("EPSG:3414")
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
print(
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

print(f"\nCorrelation (Lampposts/km² vs. Crimes/km²): {corr_density:.3f}")
print(f"Correlation (Lampposts/km² vs. Avg 3-Yr Crime Count): {corr_raw_crime:.3f}")

# 10. Save final cleaned dataset to CSV
final_df.to_csv("singapore_lamppost_crime_analysis.csv", index=False)
print("\nSaved final dataset to singapore_lamppost_crime_analysis.csv!")

# 11. Export Crime Type Breakdown (for Power BI cleaning-justification chart)
crime_types_only = npc_only[
    npc_only["Crime_Type"] != "Total Selected Major Offences"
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

crime_breakdown.to_csv("crime_breakdown_by_type.csv", index=False)
print("\n--- Crime Type Breakdown (2023–2025) ---")
print(crime_breakdown.sort_values(by="avg_crime_3yr", ascending=False))
print("Saved crime_breakdown_by_type.csv!")

