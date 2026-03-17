from dotenv import load_dotenv 
import os

load_dotenv()  # loads variables from .env
API_KEY = os.getenv("OPENWEATHER_API_KEY")  # This reads your real key from .env
print("API KEY LOADED:", API_KEY)
import requests
from flask import Flask, render_template, request, redirect, url_for, session
import json

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "fallback-secret")

BASE_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"

DATA_FILE = os.path.join(app.root_path, "data", "weather_data.json")


# Load favorite cities from JSON
def load_favorites():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)

    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump([], f)

    with open(DATA_FILE, "r") as f:
        return json.load(f)


def save_favorites(favorites):
    with open(DATA_FILE, "w") as f:
        json.dump(favorites, f, indent=4)

# Fetch current weather
def fetch_weather(city):
    params = {"q": city, "appid": API_KEY, "units": "metric"}
    response = requests.get(BASE_URL, params=params)
    return response.json()

# Fetch 5-day forecast
def fetch_forecast(city):
    params = {"q": city, "appid": API_KEY, "units": "metric"}
    response = requests.get(FORECAST_URL, params=params)
    return response.json()

@app.route("/", methods=["GET", "POST"])
def index():
    favorites = load_favorites()
    search_history = session.get("search_history", [])

    if request.method == "POST":
        city = request.form["city"]
        if city:
            # Update search history
            if city not in search_history:
                search_history.append(city)
            session["search_history"] = search_history[-5:]  # keep last 5 searches
            return redirect(url_for("city_weather", city=city))

    return render_template("index.html", favorites=favorites, search_history=search_history)

@app.route("/city/<city>")
def city_weather(city):
    weather_data = fetch_weather(city)
    forecast_data = fetch_forecast(city)
    error = None

    if weather_data.get("cod") != 200:
        error = weather_data.get("message", "City not found")
        weather_data = None
        forecast_data = None

    icon_url = None
    if weather_data:
        icon_code = weather_data["weather"][0]["icon"]
        icon_url = f"http://openweathermap.org/img/wn/{icon_code}@2x.png"

    # Process forecast to get one entry per day (simplified)
    forecast_list = []
    if forecast_data and forecast_data.get("cod") == "200":
        processed_dates = set()
        for entry in forecast_data["list"]:
            date = entry["dt_txt"].split(" ")[0]
            if date not in processed_dates:
                forecast_list.append({
                    "date": date,
                    "temp": entry["main"]["temp"],
                    "description": entry["weather"][0]["description"],
                    "icon": f"http://openweathermap.org/img/wn/{entry['weather'][0]['icon']}@2x.png"
                })
                processed_dates.add(date)
            if len(forecast_list) == 5:
                break

    return render_template("city_weather.html",
                           weather_data=weather_data,
                           forecast_list=forecast_list,
                           icon_url=icon_url,
                           error=error)

@app.route("/add_favorite/<city>")
def add_favorite(city):
    favorites = load_favorites()
    if city not in favorites:
        favorites.append(city)
        save_favorites(favorites)
    return redirect(url_for("index"))

@app.route("/remove_favorite/<city>")
def remove_favorite(city):
    favorites = load_favorites()
    if city in favorites:
        favorites.remove(city)
        save_favorites(favorites)
    return redirect(url_for("index"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)