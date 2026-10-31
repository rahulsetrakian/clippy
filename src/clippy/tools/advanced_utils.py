"""Advanced utility tools for Clippy — Dictionary, Translation, Unit Conversion."""
import urllib.request
import urllib.parse
import json
from .registry import registry

_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

@registry.register(
    name="get_definition",
    description="Get the definition of an English word.",
    parameters={
        "type": "object",
        "properties": {
            "word": {"type": "string", "description": "The word to define"}
        },
        "required": ["word"]
    }
)
def get_definition(word: str) -> str:
    """Fetch word definition from Free Dictionary API."""
    try:
        url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{urllib.parse.quote(word)}"
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        resp = urllib.request.urlopen(req, timeout=5)
        data = json.loads(resp.read())
        
        if data and isinstance(data, list):
            meanings = data[0].get("meanings", [])
            if meanings:
                definition = meanings[0].get("definitions", [{}])[0].get("definition", "")
                if definition:
                    return f"The definition of {word} is: {definition}"
        return f"I couldn't find a definition for {word}."
    except Exception as e:
        return f"I couldn't look that up right now. Error: {str(e)}"

@registry.register(
    name="translate_text",
    description="Translate English text to another language.",
    parameters={
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "The English text to translate"},
            "target_lang": {"type": "string", "description": "Target language name or code, e.g. 'Spanish', 'French', 'hi' (Hindi), 'es' (Spanish)"}
        },
        "required": ["text", "target_lang"]
    }
)
def translate_text(text: str, target_lang: str) -> str:
    """Translate text using MyMemory API."""
    try:
        # Common language mapping
        lang_map = {
            "spanish": "es", "french": "fr", "german": "de", "italian": "it", 
            "hindi": "hi", "japanese": "ja", "chinese": "zh", "russian": "ru",
            "portuguese": "pt", "arabic": "ar"
        }
        lang = target_lang.lower().strip()
        lang_code = lang_map.get(lang, lang)
        
        url = f"https://api.mymemory.translated.net/get?q={urllib.parse.quote(text)}&langpair=en|{lang_code}"
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        resp = urllib.request.urlopen(req, timeout=5)
        data = json.loads(resp.read())
        
        translated = data.get("responseData", {}).get("translatedText", "")
        if translated:
            return f"In {target_lang.capitalize()}, that translates to: {translated}."
        return f"I couldn't translate that to {target_lang}."
    except Exception as e:
        return f"Translation error: {str(e)}"

@registry.register(
    name="convert_units",
    description="Convert units of length, weight, or temperature.",
    parameters={
        "type": "object",
        "properties": {
            "value": {"type": "number", "description": "The numerical value"},
            "from_unit": {"type": "string", "description": "The source unit, e.g. 'miles', 'kg', 'celsius'"},
            "to_unit": {"type": "string", "description": "The target unit, e.g. 'km', 'pounds', 'fahrenheit'"}
        },
        "required": ["value", "from_unit", "to_unit"]
    }
)
def convert_units(value: float, from_unit: str, to_unit: str) -> str:
    """Convert common units mathematically."""
    try:
        f = from_unit.lower().strip().rstrip('s')
        t = to_unit.lower().strip().rstrip('s')
        
        # Temperature
        if f in ['c', 'celsiu'] and t in ['f', 'fahrenheit']:
            res = (value * 9/5) + 32
            return f"{value} degrees Celsius is {res:.1f} degrees Fahrenheit."
        elif f in ['f', 'fahrenheit'] and t in ['c', 'celsiu']:
            res = (value - 32) * 5/9
            return f"{value} degrees Fahrenheit is {res:.1f} degrees Celsius."
        
        # Distance (to meters base)
        dist = {
            'm': 1, 'meter': 1, 'km': 1000, 'kilometer': 1000, 'cm': 0.01, 'centimeter': 0.01, 
            'mm': 0.001, 'millimeter': 0.001, 'mi': 1609.34, 'mile': 1609.34, 
            'ft': 0.3048, 'foot': 0.3048, 'inch': 0.0254
        }
        
        if f in dist and t in dist:
            res = value * (dist[f] / dist[t])
            return f"{value} {from_unit} is equal to {res:.2f} {to_unit}."
            
        # Weight (to kg base)
        weight = {
            'kg': 1, 'kilogram': 1, 'g': 0.001, 'gram': 0.001, 
            'lb': 0.453592, 'pound': 0.453592, 'oz': 0.0283495, 'ounce': 0.0283495
        }
        if f in weight and t in weight:
            res = value * (weight[f] / weight[t])
            return f"{value} {from_unit} is equal to {res:.2f} {to_unit}."
            
        return f"I don't know how to convert from {from_unit} to {to_unit} yet."
    except Exception as e:
        return f"Conversion error: {str(e)}"
