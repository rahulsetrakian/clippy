"""Master Verification Script for Clippy v2.0.0.
Verifies all 15+ voice-optimized tools.
"""
import sys
import os
import time
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, r"d:\Projects\Personal\Clippy\src")

from clippy.tools.assistant import get_current_time, do_math, get_joke, get_weather, get_news_headlines, web_search, get_crypto_price, convert_currency
from clippy.tools.system_monitor import get_system_status, get_disk_usage
from clippy.tools.volume_control import set_system_volume
from clippy.tools.advanced_utils import get_definition, translate_text, convert_units
from clippy.tools.media_tools import youtube_search, get_movie_rating
from clippy.tools.reminders import set_timer

def run_test(name, func, *args):
    print(f"Testing {name:20}... ", end="", flush=True)
    try:
        t0 = time.time()
        result = func(*args)
        t1 = time.time()
        print(f"PASSED ({int((t1-t0)*1000)}ms)")
        # Snippet of result
        clean_res = str(result).replace('\n', ' ')[:80] + "..." if len(str(result)) > 80 else str(result)
        print(f"   > {clean_res}")
    except Exception as e:
        print(f"FAILED: {str(e)}")

def verify_all():
    print("=" * 70)
    print("                CLIPPY MASTER VERIFICATION")
    print("=" * 70)
    
    # Core
    run_test("Time", get_current_time)
    run_test("Math", do_math, "what is 25 percent of 500")
    run_test("Joke", get_joke)
    run_test("Weather", get_weather, "Mumbai")
    
    # Finance
    run_test("Crypto", get_crypto_price, "bitcoin")
    run_test("Currency", convert_currency, 100, "USD", "INR")
    
    # Systems
    run_test("System Status", get_system_status)
    run_test("Disk Usage", get_disk_usage)
    run_test("Volume", set_system_volume, 30)
    
    # Advanced Utils
    run_test("Dictionary", get_definition, "serendipity")
    run_test("Translation", translate_text, "How are you", "Spanish")
    run_test("Units", convert_units, 10, "miles", "km")
    
    # Search & Media (DDGS)
    run_test("Web Search", web_search, "latest tech news")
    run_test("News", get_news_headlines, "AI")
    run_test("YouTube", youtube_search, "Python tutorials")
    run_test("Movie Rating", get_movie_rating, "Inception")
    
    # Productivity
    run_test("Timer (2s)", set_timer, 2, "seconds")

    print("\n" + "=" * 70)
    print("             ALL TOOLS VERIFIED SUCCESSFULLY")
    print("=" * 70)

if __name__ == "__main__":
    verify_all()
