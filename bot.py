
import json
import urllib.request
from datetime import datetime, timezone


def get_market_data():
    url = "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=60"

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "ReTrade-Bot/1.0"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    if data.get("error"):
        raise RuntimeError(str(data["error"]))

    result = data["result"]
    pair_key = next(key for key in result if key != "last")

    return result[pair_key]


def calculate_rsi(prices, period=14):
    changes = [
        prices[i] - prices[i - 1]
        for i in range(1, len(prices))
    ]

    gains = [max(change, 0) for change in changes]
    losses = [abs(min(change, 0)) for change in changes]

    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def analyze_market(candles):
    # Incomplete candle ko ignore karenge
    closed_candles = candles[:-1]

    closes = [float(candle[4]) for candle in closed_candles]
    highs = [float(candle[2]) for candle in closed_candles]
    lows = [float(candle[3]) for candle in closed_candles]

    if len(closes) < 30:
        raise RuntimeError("Not enough market data.")

    previous_sma_5 = sum(closes[-6:-1]) / 5
    previous_sma_20 = sum(closes[-21:-1]) / 20

    sma_5 = sum(closes[-5:]) / 5
    sma_20 = sum(closes[-20:]) / 20

    rsi = calculate_rsi(closes)

    price = closes[-1]

    # Recent 20-candle average price range
    ranges = [
        (highs[i] - lows[i]) / closes[i] * 100
        for i in range(-20, 0)
    ]

    volatility = sum(ranges) / len(ranges)

    if sma_5 > sma_20:
        trend = "BULLISH"
    elif sma_5 < sma_20:
        trend = "BEARISH"
    else:
        trend = "SIDEWAYS"

    if previous_sma_5 <= previous_sma_20 and sma_5 > sma_20:
        signal = "BUY"
        reason = "Bullish SMA crossover detected."

    elif previous_sma_5 >= previous_sma_20 and sma_5 < sma_20:
        signal = "SELL"
        reason = "Bearish SMA crossover detected."

    else:
        signal = "HOLD"
        reason = "No new SMA crossover detected."

    warnings = []

    if rsi >= 70:
        warnings.append("RSI indicates overbought conditions.")

    elif rsi <= 30:
        warnings.append("RSI indicates oversold conditions.")

    if volatility >= 2:
        warnings.append("High market volatility detected.")

    return {
        "price": price,
        "sma_5": sma_5,
        "sma_20": sma_20,
        "rsi": rsi,
        "trend": trend,
        "volatility": volatility,
        "signal": signal,
        "reason": reason,
        "warnings": warnings
    }


def run_bot():
    print("=" * 45)
    print("RE TRADE - AI CRYPTO TRADING BOT")
    print("=" * 45)

    print("Mode: PAPER TRADING")
    print("Live Trading: DISABLED")
    print("Leverage: DISABLED")

    try:
        print("\nConnecting to Kraken market data...")

        candles = get_market_data()
        analysis = analyze_market(candles)

        print("\n--- MARKET ANALYSIS ---")
        print(f"Time: {datetime.now(timezone.utc)}")
        print(f"BTC Price: ${analysis['price']:,.2f}")
        print(f"SMA 5: ${analysis['sma_5']:,.2f}")
        print(f"SMA 20: ${analysis['sma_20']:,.2f}")
        print(f"RSI: {analysis['rsi']:.2f}")
        print(f"Market Trend: {analysis['trend']}")
        print(f"Volatility: {analysis['volatility']:.2f}%")

        print("\n--- TRADING DECISION ---")
        print(f"Signal: {analysis['signal']}")
        print(f"Reason: {analysis['reason']}")

        print("\n--- RISK ANALYSIS ---")

        if analysis["warnings"]:
            for warning in analysis["warnings"]:
                print(f"WARNING: {warning}")
        else:
            print("No warning from current indicator checks.")

        print("\nAnalysis completed successfully!")
        print("No real trades were placed.")

    except Exception as error:
        print("\nBot error:")
        print(error)
        raise


if __name__ == "__main__":
    run_bot()
