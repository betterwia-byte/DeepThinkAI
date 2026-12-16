import json
import urllib.request

API = "https://api.weather-demo.invalid/v1/now?city="


def current_temp(city):
    """Température actuelle (°C) renvoyée par l'API météo du fournisseur."""
    with urllib.request.urlopen(API + city, timeout=10) as r:
        return float(json.load(r)["temp_c"])
