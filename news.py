import requests

def get_headlines(api_key: str, country: str = "us", limit: int = 5):
    url = "https://newsapi.org/v2/top-headlines"
    params = {"apiKey": api_key, "country": country, "pageSize": limit}
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()
    articles = data.get("articles", [])
    headlines = [a["title"] for a in articles if a.get("title")]
    return headlines[:limit]
