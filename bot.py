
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

    print("\nConnecting to Kraken historical market data...")

    url = "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=60"

    try:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "AI-Crypto-Bot/1.0"}
        )

        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))

        if data.get("error"):
            raise RuntimeError(str(data["error"]))

        result = data["result"]

        pair_key = next(key for key in result if key != "last")
        candles = result[pair_key]

        if len(candles) < 20:
            raise RuntimeError("Not enough historical candles received.")

        closes = [float(candle[4]) for candle in candles]

        last_price = closes[-1]
        sma_5 = sum(closes[-5:]) / 5
        sma_20 = sum(closes[-20:]) / 20

        print("\n--- BTC HISTORICAL MARKET DATA ---")
        print(f"Time: {datetime.now(timezone.utc)}")
        print(f"BTC Price: ${last_price:,.2f}")
        print(f"Total Candles: {len(candles)}")
        print("Candle Interval: 1 Hour")

        print("\n--- TECHNICAL ANALYSIS ---")
        print(f"5 Period SMA: ${sma_5:,.2f}")
        print(f"20 Period SMA: ${sma_20:,.2f}")

        if sma_5 > sma_20:
            trend = "BULLISH"
        elif sma_5 < sma_20:
            trend = "BEARISH"
        else:
            trend = "SIDEWAYS"

        print(f"Market Trend: {trend}")

        print("\n--- LAST 5 CANDLES ---")

        for candle in candles[-5:]:
            candle_time = datetime.fromtimestamp(
                int(candle[0]), timezone.utc
            )

            print(
                f"{candle_time} | "
                f"Open: ${float(candle[1]):,.2f} | "
                f"Close: ${float(candle[4]):,.2f}"
            )

        print("\nMarket analysis completed successfully!")
        print("No real trades were placed.")

    except Exception as error:
        print("\nMarket data analysis failed.")
        print(f"Error: {error}")
        raise


if __name__ == "__main__":
    run_bot()
