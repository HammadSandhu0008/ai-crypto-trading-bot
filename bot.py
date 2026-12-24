
import json
import urllib.request
from datetime import datetime, timezone


def get_market_data():
    url = "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=60"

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

    return result[pair_key]


def calculate_signal(candles):
    # Kraken ka last candle abhi incomplete ho sakta hai.
    # Is liye sirf closed candles use karenge.
    closed_candles = candles[:-1]

    closes = [float(candle[4]) for candle in closed_candles]

    if len(closes) < 22:
        raise RuntimeError("Not enough closed candles.")

    previous_sma_5 = sum(closes[-6:-1]) / 5
    previous_sma_20 = sum(closes[-21:-1]) / 20

    current_sma_5 = sum(closes[-5:]) / 5
    current_sma_20 = sum(closes[-20:]) / 20

    if previous_sma_5 <= previous_sma_20 and current_sma_5 > current_sma_20:
        signal = "BUY"

    elif previous_sma_5 >= previous_sma_20 and current_sma_5 < current_sma_20:
        signal = "SELL"

    else:
        signal = "HOLD"

    return closes[-1], current_sma_5, current_sma_20, signal


def run_bot():
    print("=" * 45)
    print("AI CRYPTO TRADING BOT")
    print("=" * 45)

    print("Mode: PAPER TRADING")
    print("Live Trading: DISABLED")
    print("Leverage: DISABLED")

    try:
        print("\nConnecting to Kraken historical market data...")

        candles = get_market_data()

        price, sma_5, sma_20, signal = calculate_signal(candles)

        print("\n--- MARKET ANALYSIS ---")
        print(f"Time: {datetime.now(timezone.utc)}")
        print(f"BTC Price: ${price:,.2f}")
        print(f"5 Period SMA: ${sma_5:,.2f}")
        print(f"20 Period SMA: ${sma_20:,.2f}")

        print("\n--- TRADING SIGNAL ---")
        print(f"Signal: {signal}")

        if signal == "BUY":
            print("Reason: Bullish SMA crossover detected.")

        elif signal == "SELL":
            print("Reason: Bearish SMA crossover detected.")

        else:
            print("Reason: No new crossover. Waiting for a signal.")

        print("\nSignal analysis completed successfully!")
        print("No real trades were placed.")

    except Exception as error:
        print("\nBot error:")
        print(error)
        raise


if __name__ == "__main__":
    run_bot()
