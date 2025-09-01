import requests

def get_weather(city: str, api_key: str):
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": api_key, "units": "metric"}
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()
    desc = data["weather"][0]["description"]
    temp_c = data["main"]["temp"]
    feels_c = data["main"]["feels_like"]
    return desc, temp_c, feels_c
