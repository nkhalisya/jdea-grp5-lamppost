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
