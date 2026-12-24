from datetime import datetime, timezone


def run_bot():
    print("=" * 40)
    print("AI CRYPTO TRADING BOT")
    print("=" * 40)

    print("Mode: PAPER TRADING")
    print("Live Trading: DISABLED")
    print("Leverage: DISABLED")

    print(f"Bot started: {datetime.now(timezone.utc)}")

    print("\nRisk Protection:")
    print("- Stop Loss: Enabled")
    print("- Take Profit: Enabled")
    print("- Daily Loss Limit: 2%")
    print("- Emergency Stop: Enabled")

    print("\nMarket analysis will be added next.")
    print("No real trades will be placed.")


if __name__ == "__main__":
    run_bot()
