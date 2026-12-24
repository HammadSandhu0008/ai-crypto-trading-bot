import json
import urllib.request
from datetime import datetime, timezone


def run_bot():
    print("=" * 45)
    print("AI CRYPTO TRADING BOT")
    print("=" * 45)

    print("Mode: PAPER TRADING")
    print("Live Trading: DISABLED")
    print("Leverage: DISABLED")

    print("\nConnecting to Kraken public market data...")

    url = "https://api.kraken.com/0/public/Ticker?pair=XBTUSD"

    try:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "AI-Crypto-Bot/1.0"}
        )

        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))

        if data.get("error"):
            raise RuntimeError(str(data["error"]))

        ticker = next(iter(data["result"].values()))

        price = float(ticker["c"][0])
        high = float(ticker["h"][1])
        low = float(ticker["l"][1])
        opening = float(ticker["o"])

        change = ((price - opening) / opening) * 100

        print("\n--- BITCOIN MARKET DATA ---")
        print(f"Time: {datetime.now(timezone.utc)}")
        print(f"BTC Price: ${price:,.2f}")
        print(f"24h High: ${high:,.2f}")
        print(f"24h Low: ${low:,.2f}")
        print(f"24h Change: {change:.2f}%")

        print("\nMarket data received successfully!")
        print("No real trades were placed.")

    except Exception as error:
        print("\nMarket data connection failed.")
        print(f"Error: {error}")
        raise


if __name__ == "__main__":
    run_bot()
