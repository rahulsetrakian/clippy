"""Final verification of all voice assistant tools."""
import time
import sys
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, r"d:\Projects\Personal\Clippy\src")

from clippy.tools.assistant import (
    get_current_time, 
    get_weather, 
    web_search, 
    get_news_headlines, 
    do_math,
    get_joke,
    get_crypto_price,
    convert_currency
)


def test_all():
    print("=" * 60)
    print("     CLIPPY VOICE TOOLS FINAL VERIFICATION")
    print("=" * 60)
    
    # 1. Time
    t = time.time()
    result = get_current_time()
    ms = (time.time() - t) * 1000
    print(f"\n[TIME {ms:.0f}ms] {result}")
    
    # 2. Weather
    for city in ["Mumbai", "Latur"]:
        t = time.time()
        result = get_weather(city)
        ms = (time.time() - t) * 1000
        print(f"[WEATHER {city} {ms:.0f}ms] {result}")
    
    # 3. Web search
    t = time.time()
    result = web_search("Python 3.13 features")
    ms = (time.time() - t) * 1000
    print(f"[SEARCH {ms:.0f}ms] {result[:200]}...")
    
    # 4. News
    t = time.time()
    result = get_news_headlines("AI")
    ms = (time.time() - t) * 1000
    print(f"[NEWS {ms:.0f}ms] {result[:200]}...")
    
    # 5. Math
    t = time.time()
    result = do_math("15% of 250")
    ms = (time.time() - t) * 1000
    print(f"[MATH {ms:.0f}ms] {result}")
    
    # 6. Joke
    t = time.time()
    result = get_joke()
    ms = (time.time() - t) * 1000
    print(f"[JOKE {ms:.0f}ms] {result}")
    
    # 7. Crypto
    t = time.time()
    result = get_crypto_price("bitcoin")
    ms = (time.time() - t) * 1000
    print(f"[CRYPTO {ms:.0f}ms] {result}")
    
    # 8. Currency
    t = time.time()
    result = convert_currency(100, "USD", "INR")
    ms = (time.time() - t) * 1000
    print(f"[CURRENCY {ms:.0f}ms] {result}")

    print("\n" + "=" * 60)
    print("             VERIFICATION COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    test_all()
