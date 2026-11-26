# pip install geopandas pandas shapely requests 
# run in terminal
import re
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

#test the api and print the first record
print()
print (len(data_features))
print (data_features[0])
print (data_features[0]['geometry'])
print (data_features[0]['geometry']['coordinates'])

# --- Convert Coordinates to Map Points ---
points = []
for feature in data_features:
    coords = feature["geometry"]["coordinates"]
    # coords is longitude, coords is latitude
    points.append(Point(coords[0], coords[1]))

lamppost_gdf = gpd.GeoDataFrame(geometry=points, crs="EPSG:4326")

# --- Load Singapore Planning Areas Map ---
planning_areas = gpd.read_file("planning_areas.geojson").to_crs("EPSG:4326")


# Extract town/planning area name (e.g., Tampines, Bedok, Pasir Ris)
def extract_area_name(desc):
    match = re.search(r"<th>PLN_AREA_N</th>\s*<td>(.*?)</td>", str(desc))
    return match.group(1).strip().title() if match else "Unknown"


if "PLN_AREA_N" not in planning_areas.columns:
    planning_areas["PLN_AREA_N"] = planning_areas["Description"].apply(
        extract_area_name
    )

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

print(grouped_lampposts)

