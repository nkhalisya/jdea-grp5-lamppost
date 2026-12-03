import lamp_posts as lp
import pandas as pd

crime_raw = pd.read_csv("datasets/crimerates.csv", skiprows=10)

# Rename first column to 'Data Series' and clean column names (e.g., '2025.0' -> '2025')
crime_raw.columns = [str(col).replace(".0", "").strip() for col in crime_raw.columns]
crime_raw = crime_raw.rename(columns={crime_raw.columns[0]: "Data Series"})

# 2. Extract Location & Crime Type from the nested rows
current_location = None
cleaned_rows = []

def to_int(value):
    number = pd.to_numeric(value, errors="coerce")
    return int(number) if pd.notna(number) else 0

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
            "2025": to_int(row["2025"]),
            "2024": to_int(row["2024"]),
            "2023": to_int(row["2023"]),
        })

structured_crime = pd.DataFrame(cleaned_rows)

# 3. Keep only individual NPC rows (drops "Central Police Division - Total" rows to avoid double-counting)
npc_only = structured_crime[
    structured_crime["Raw_Location"].str.contains("NPC", case=False, na=False)
].copy()

lp.planning_areas["PLN_AREA_N"] = lp.planning_areas["PLN_AREA_N"].replace(lp.ura_to_npc_town)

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

# Check all unique Planning Area names
# print(sorted(npc_only["PLN_AREA_N"].unique())) 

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

#  checks
# 238
print(f"\nTotal number of crimes in 2023 raw_location: {outdoor_crimes["2023"].sum()}")
print(f"Total number of crimes in 2023 grouped: {grouped_crime["2023"].sum()}")

# 230
print(f"\nTotal number of crimes in 2024 raw_location: {outdoor_crimes["2024"].sum()}")
print(f"Total number of crimes in 2024 grouped: {grouped_crime["2024"].sum()}")

#  220
print(f"\nTotal number of crimes in 2025 raw_location: {outdoor_crimes["2025"].sum()}")
print(f"Total number of crimes in 2025 grouped: {grouped_crime["2025"].sum()}")

print(f"\nSum of 3-year crime average: {grouped_crime['avg_crime_3yr'].sum()}") # 229.39999999999998

# * generate files for visibility
# ** crime rate csv raw data
crime_raw.to_json("output/testing/cr_raw.json", orient="records", indent=4)

# ** outdoor crime raw data
outdoor_crimes.to_csv("output/testing/cr_outdoor_raw.csv", index=0)

# ** total outdoor crime rates grouped by PLN_AREA_N
grouped_crime.to_csv("output/testing/cr_outdoor_grouped_N.csv", index=0)