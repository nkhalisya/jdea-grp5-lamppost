# pip install geopy     # run in terminal
from geopy.geocoders import Nominatim

import requests
          
dataset_id = "d_ca109de3e83efdd9a10bc5f3dda70a98"
url = "https://api-open.data.gov.sg/v1/public/api/datasets/" + dataset_id + "/poll-download"
        
response = requests.get(url)
json_data = response.json()
if json_data['code'] != 0:
    print(json_data['errMsg'])
    exit(1)

url = json_data['data']['url']
response = requests.get(url)
data = response.json()
data_features = data['features']

print()
print (len(data_features))
print (data_features[0])
print (data_features[0]['geometry'])
print (data_features[0]['geometry']['coordinates'])

coordinates = data_features[0]['geometry']['coordinates']
lat = coordinates[1]
long = coordinates[0]

# 1. Initialize the geocoder with a custom user_agent name
geolocator = Nominatim(user_agent="my_geocoder_app")

# 2. Define your coordinates as "latitude, longitude"
coordinates = (lat, long)  # (latitude, longitude)

# 3. Reverse geocode the coordinates
location = geolocator.reverse(coordinates)

# 4. Print the results
print()
if location:
    print("Full Address:", location.address)
    print("Raw Data:", location.raw['address']) # Access specific parts like city, country, postcode
else:
    print("Location not found.")


