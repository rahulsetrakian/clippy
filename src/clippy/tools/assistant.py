"""Voice assistant tools — time, weather, news, web search, math, jokes, crypto, currency."""
import re
import json
import urllib.request
import urllib.parse
import warnings
from datetime import datetime
from .registry import registry

# Consistent user agent to avoid 403 Forbidden errors
_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

@registry.register(
    name="get_current_time",
    description="Get the current date, time, and day of the week.",
    parameters={
        "type": "object",
        "properties": {},
        "required": []
    }
)
def get_current_time() -> str:
    now = datetime.now()
    return now.strftime("It is %I:%M %p on %A, %B %d, %Y.")


# ---------------------------------------------------------------------------
# Web Search via duckduckgo-search package (reliable)
# ---------------------------------------------------------------------------

@registry.register(
    name="web_search",
    description="Search the web for current information.",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "The search query"}
        },
        "required": ["query"]
    }
)
def web_search(query: str) -> str:
    """Search DuckDuckGo and return a speakable summary."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from ddgs import DDGS
            results = list(DDGS().text(query, max_results=3))
        
        if not results:
            return "I couldn't find any results for that search."
        
        # Build speakable summary from snippets
        parts = []
        for r in results:
            body = r.get("body", "")
            if body:
                # Clean up dates and formatting
                body = re.sub(r'\w{3}\s+\d{1,2},\s+\d{4}\s+·\s+', '', body)
                parts.append(body)
        
        if not parts:
            return "I couldn't find any useful results."
        return ". ".join(parts)
    except Exception as e:
        return f"Search failed: {str(e)}"


# ---------------------------------------------------------------------------
# Weather via Open-Meteo (free, no API key, reliable)
# ---------------------------------------------------------------------------

_WEATHER_CODES = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "depositing rime fog",
    51: "light drizzle", 53: "moderate drizzle", 55: "dense drizzle",
    61: "slight rain", 63: "moderate rain", 65: "heavy rain",
    71: "slight snow", 73: "moderate snow", 75: "heavy snow",
    80: "slight rain showers", 81: "moderate rain showers", 82: "violent rain showers",
    95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with heavy hail",
}


def _geocode(city: str) -> tuple:
    """Geocode a city name to (lat, lon, display_name)."""
    encoded = urllib.parse.quote_plus(city)
    url = f"https://geocoding-api.open-meteo.com/v1/search?name={encoded}&count=1"
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    resp = urllib.request.urlopen(req, timeout=5)
    data = json.loads(resp.read())
    if not data.get("results"):
        return None
    loc = data["results"][0]
    return loc["latitude"], loc["longitude"], loc.get("name", city)


@registry.register(
    name="get_weather",
    description="Get the current weather for a location.",
    parameters={
        "type": "object",
        "properties": {
            "location": {"type": "string", "description": "City name"}
        },
        "required": []
    }
)
def get_weather(location: str = "") -> str:
    """Fetch weather from Open-Meteo API (free, no key needed)."""
    try:
        if not location:
            location = "Mumbai"  # default fallback
        
        geo = _geocode(location)
        if not geo:
            return f"Sorry, I couldn't find the city {location}."
        
        lat, lon, name = geo
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}"
            f"&current=temperature_2m,weather_code,wind_speed_10m,relative_humidity_2m"
            f"&timezone=auto"
        )
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        resp = urllib.request.urlopen(req, timeout=5)
        wx = json.loads(resp.read())
        
        current = wx.get("current", {})
        temp = current.get("temperature_2m", "unknown")
        code = current.get("weather_code", 0)
        wind = current.get("wind_speed_10m", "unknown")
        humidity = current.get("relative_humidity_2m", "unknown")
        desc = _WEATHER_CODES.get(code, f"weather code {code}")
        
        return (
            f"In {name}, it's currently {temp} degrees Celsius with {desc}. "
            f"Wind speed is {wind} kilometers per hour and humidity is {humidity} percent."
        )
    except Exception as e:
        return f"Weather error: {str(e)}"


# ---------------------------------------------------------------------------
# News headlines via duckduckgo-search news API
# ---------------------------------------------------------------------------

@registry.register(
    name="get_news_headlines",
    description="Get the latest news headlines.",
    parameters={
        "type": "object",
        "properties": {
            "topic": {"type": "string", "description": "Optional topic for news"}
        },
        "required": []
    }
)
def get_news_headlines(topic: str = "") -> str:
    """Fetch news headlines from DuckDuckGo news API."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from ddgs import DDGS
            ddgs = DDGS()
            
            if topic:
                results = list(ddgs.news(topic, max_results=4))
            else:
                results = list(ddgs.news("world", max_results=4))
        
        if not results:
            return "I couldn't find any news right now."
        
        # Build a speakable news summary
        parts = []
        for r in results:
            title = r.get("title", "")
            body = r.get("body", "")
            if title:
                parts.append(f"{title}. {body}" if body else title)
        
        if not parts:
            return "No news available right now."
        return ". ".join(parts[:3])  # Limit to 3 headlines to keep it short
    except Exception as e:
        return f"News error: {str(e)}"


# ---------------------------------------------------------------------------
# Math
# ---------------------------------------------------------------------------

@registry.register(
    name="do_math",
    description="Calculate a mathematical expression.",
    parameters={
        "type": "object",
        "properties": {
            "expression": {"type": "string", "description": "The math expression, e.g. '2 + 2', 'sqrt(144)'"}
        },
        "required": ["expression"]
    }
)
def do_math(expression: str) -> str:
    """Safely evaluate a math expression."""
    import math
    try:
        expr = expression.lower().strip()
        expr = expr.replace("% of", "* 0.01 *")
        expr = expr.replace("^", "**")
        expr = expr.replace("x", "*")
        
        allowed = {
            "sqrt": math.sqrt, "abs": abs, "round": round,
            "sin": math.sin, "cos": math.cos, "tan": math.tan,
            "log": math.log, "log10": math.log10, "pi": math.pi,
            "e": math.e, "pow": pow, "ceil": math.ceil, "floor": math.floor,
        }
        result = eval(expr, {"__builtins__": {}}, allowed)
        return f"{expression} equals {result}"
    except Exception as e:
        return f"Could not calculate: {expression}. Error: {str(e)}"


# ---------------------------------------------------------------------------
# Fun & Extra Utilities
# ---------------------------------------------------------------------------

@registry.register(
    name="get_joke",
    description="Get a random dad joke.",
    parameters={
        "type": "object",
        "properties": {},
        "required": []
    }
)
def get_joke() -> str:
    """Fetch a random dad joke."""
    try:
        url = "https://icanhazdadjoke.com/"
        req = urllib.request.Request(url, headers={"Accept": "text/plain", "User-Agent": _USER_AGENT})
        resp = urllib.request.urlopen(req, timeout=5)
        return resp.read().decode("utf-8").strip()
    except Exception as e:
        return f"I couldn't think of a joke right now. Error: {str(e)}"


@registry.register(
    name="get_crypto_price",
    description="Get the current price of a cryptocurrency in USD.",
    parameters={
        "type": "object",
        "properties": {
            "symbol": {"type": "string", "description": "Crypto symbol or name, e.g. 'bitcoin', 'eth', 'solana'"}
        },
        "required": ["symbol"]
    }
)
def get_crypto_price(symbol: str) -> str:
    """Fetch crypto price from CoinGecko."""
    try:
        sym = symbol.lower().strip()
        # Common mapping
        mapping = {"btc": "bitcoin", "eth": "ethereum", "sol": "solana", "doge": "dogecoin"}
        coin_id = mapping.get(sym, sym)
        
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd"
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        resp = urllib.request.urlopen(req, timeout=5)
        data = json.loads(resp.read())
        
        if coin_id in data:
            price = data[coin_id]["usd"]
            return f"The current price of {symbol.upper()} is {price} US dollars."
        return f"I couldn't find the price for {symbol}."
    except Exception as e:
        return f"Crypto price error: {str(e)}"


@registry.register(
    name="convert_currency",
    description="Convert an amount from one currency to another.",
    parameters={
        "type": "object",
        "properties": {
            "amount": {"type": "number", "description": "The amount to convert"},
            "from_currency": {"type": "string", "description": "Source currency code, e.g. 'USD', 'EUR', 'INR'"},
            "to_currency": {"type": "string", "description": "Target currency code, e.g. 'EUR', 'INR', 'USD'"}
        },
        "required": ["amount", "from_currency", "to_currency"]
    }
)
def convert_currency(amount: float, from_currency: str, to_currency: str) -> str:
    """Convert currency using Frankfurter API."""
    try:
        f_cur = from_currency.upper().strip()
        t_cur = to_currency.upper().strip()
        url = f"https://api.frankfurter.app/latest?amount={amount}&from={f_cur}&to={t_cur}"
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        resp = urllib.request.urlopen(req, timeout=5)
        data = json.loads(resp.read())
        
        if "rates" in data and t_cur in data["rates"]:
            result = data["rates"][t_cur]
            return f"{amount} {f_cur} is equal to {result} {t_cur}."
        return f"I couldn't convert from {f_cur} to {t_cur}."
    except Exception as e:
        return f"Currency conversion error: {str(e)}"
