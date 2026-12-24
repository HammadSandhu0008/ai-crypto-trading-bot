
import ccxt
from datetime import datetime, timezone


def run_bot():
    print("=" * 45)
    print("AI CRYPTO TRADING BOT")
    print("=" * 45)

    print("Mode: PAPER TRADING")
    print("Live Trading: DISABLED")
    print("Leverage: DISABLED")

    print("\nConnecting to Binance public market data...")

    try:
        exchange = ccxt.binance({
            "enableRateLimit": True
        })

        ticker = exchange.fetch_ticker("BTC/USDT")

        print("\n--- BITCOIN MARKET DATA ---")
        print(f"Time: {datetime.now(timezone.utc)}")
        print(f"BTC Price: ${ticker['last']:,.2f}")
        print(f"24h High: ${ticker['high']:,.2f}")
        print(f"24h Low: ${ticker['low']:,.2f}")
        print(f"24h Change: {ticker['percentage']}%")

        print("\nMarket data received successfully!")
        print("No real trades were placed.")

    except Exception as error:
        print("\nMarket data connection failed.")
        print(f"Error: {error}")
        raise


if __name__ == "__main__":
    run_bot()
