
import json
import os
import urllib.request
from datetime import datetime, timezone

STATE_FILE = "state.json"
DASHBOARD_FILE = "dashboard.json"

STARTING_BALANCE = 10.00
TRADE_SIZE_PERCENT = 10

STOP_LOSS_PERCENT = 2
TAKE_PROFIT_PERCENT = 4
DAILY_MAX_LOSS_PERCENT = 2


def now():
    return datetime.now(timezone.utc).isoformat()


def today():
    return datetime.now(timezone.utc).date().isoformat()


def load_state():
    if not os.path.exists(STATE_FILE):
        return {
            "balance": STARTING_BALANCE,
            "position": None,
            "trade_history": [],
            "daily_date": None,
            "daily_start_equity": None,
            "daily_loss_limit_hit": False
        }

    with open(STATE_FILE, "r") as file:
        state = json.load(file)

    required = ["balance", "position", "trade_history"]

    if not all(key in state for key in required):
        raise RuntimeError("Invalid state.json structure.")

    state.setdefault("daily_date", None)
    state.setdefault("daily_start_equity", None)
    state.setdefault("daily_loss_limit_hit", False)

    return state


def save_state(account):
    with open(STATE_FILE, "w") as file:
        json.dump(account, file, indent=4)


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


def calculate_equity(account, price):
    position_value = 0

    if account["position"] is not None:
        position_value = (
            account["position"]["quantity"] * price
        )

    return account["balance"] + position_value


def close_position(account, price, reason):
    position = account["position"]

    sale_value = position["quantity"] * price
    profit_loss = sale_value - position["invested"]

    account["balance"] = round(
        account["balance"] + sale_value, 8
    )

    account["trade_history"].append({
        "type": "SELL",
        "reason": reason,
        "price": price,
        "quantity": position["quantity"],
        "amount": sale_value,
        "profit_loss": round(profit_loss, 8),
        "time": now()
    })

    account["position"] = None

    print(f"\nPAPER SELL EXECUTED: {reason}")
    print(f"Exit Price: ${price:,.2f}")
    print(f"Virtual Profit/Loss: ${profit_loss:.4f}")


def paper_trade(signal, price, account):
    print("\n--- PAPER TRADING ---")

    current_day = today()
    equity = calculate_equity(account, price)

    if account["daily_date"] != current_day:
        account["daily_date"] = current_day
        account["daily_start_equity"] = equity
        account["daily_loss_limit_hit"] = False

        print("New daily risk period started.")

    if account["daily_start_equity"] is None:
        account["daily_start_equity"] = equity

    daily_start = account["daily_start_equity"]
    daily_loss = daily_start - equity
    daily_loss_limit = (
        daily_start * DAILY_MAX_LOSS_PERCENT / 100
    )

    if daily_loss >= daily_loss_limit:
        if account["position"] is not None:
            close_position(
                account,
                price,
                "DAILY MAXIMUM LOSS"
            )

        account["daily_loss_limit_hit"] = True

    if account["daily_loss_limit_hit"]:
        print("DAILY LOSS LIMIT REACHED.")
        print("Trading paused until the next UTC day.")

    else:
        position = account["position"]
        risk_exit = False

        if position is not None:
            entry_price = position["entry_price"]

            stop_price = entry_price * (
                1 - STOP_LOSS_PERCENT / 100
            )

            target_price = entry_price * (
                1 + TAKE_PROFIT_PERCENT / 100
            )

            if price <= stop_price:
                close_position(
                    account,
                    price,
                    "STOP LOSS"
                )
                risk_exit = True

            elif price >= target_price:
                close_position(
                    account,
                    price,
                    "TAKE PROFIT"
                )
                risk_exit = True

        if not risk_exit:

            if signal == "BUY" and account["position"] is None:
                trade_amount = round(
                    account["balance"] * TRADE_SIZE_PERCENT / 100,
                    8
                )

                if trade_amount <= 0:
                    print("Insufficient virtual balance.")

                else:
                    quantity = trade_amount / price

                    account["balance"] = round(
                        account["balance"] - trade_amount, 8
                    )

                    account["position"] = {
                        "entry_price": price,
                        "quantity": quantity,
                        "invested": trade_amount,
                        "entry_time": now()
                    }

                    account["trade_history"].append({
                        "type": "BUY",
                        "price": price,
                        "quantity": quantity,
                        "amount": trade_amount,
                        "time": now()
                    })

                    print("PAPER BUY EXECUTED")
                    print(f"Entry Price: ${price:,.2f}")
                    print(f"Investment: ${trade_amount:.4f}")

            elif signal == "SELL" and account["position"] is not None:
                close_position(
                    account,
                    price,
                    "SELL SIGNAL"
                )

            else:
                print("No paper trade executed.")

    position_value = 0

    if account["position"] is not None:
        position_value = (
            account["position"]["quantity"] * price
        )

    total_equity = account["balance"] + position_value

    daily_loss = max(
        0,
        account["daily_start_equity"] - total_equity
    )

    print("\n--- RISK STATUS ---")
    print(f"Stop Loss: {STOP_LOSS_PERCENT}%")
    print(f"Take Profit: {TAKE_PROFIT_PERCENT}%")
    print(f"Daily Loss Limit: {DAILY_MAX_LOSS_PERCENT}%")
    print(f"Daily Loss So Far: ${daily_loss:.4f}")
    print(
        "Daily Trading Status: "
        + ("PAUSED" if account["daily_loss_limit_hit"] else "ACTIVE")
    )

    print("\n--- ACCOUNT STATUS ---")
    print(f"Available Balance: ${account['balance']:.4f}")
    print(f"Open Position Value: ${position_value:.4f}")
    print(f"Total Virtual Equity: ${total_equity:.4f}")
    print(f"Recorded Events: {len(account['trade_history'])}")


def save_dashboard(account, analysis):
    price = analysis["price"]
    position = account["position"]

    position_value = 0
    unrealized_pnl = 0

    if position is not None:
        position_value = position["quantity"] * price
        unrealized_pnl = position_value - position["invested"]

    total_equity = account["balance"] + position_value
    daily_start = account["daily_start_equity"] or total_equity

    daily_pnl = total_equity - daily_start

    dashboard_data = {
        "last_updated": now(),
        "mode": "PAPER TRADING",
        "live_trading": False,
        "leverage": False,
        "market": {
            "symbol": "BTC/USD",
            "price": price,
            "sma_5": analysis["sma_5"],
            "sma_20": analysis["sma_20"],
            "rsi": analysis["rsi"],
            "trend": analysis["trend"],
            "volatility": analysis["volatility"],
            "signal": analysis["signal"],
            "reason": analysis["reason"],
            "warnings": analysis["warnings"]
        },
        "account": {
            "starting_balance": STARTING_BALANCE,
            "balance": account["balance"],
            "position_value": position_value,
            "total_equity": total_equity,
            "open_positions": 1 if position else 0,
            "today_pnl": daily_pnl,
            "unrealized_pnl": unrealized_pnl
        },
        "position": position,
        "risk": {
            "stop_loss_percent": STOP_LOSS_PERCENT,
            "take_profit_percent": TAKE_PROFIT_PERCENT,
            "daily_max_loss_percent": DAILY_MAX_LOSS_PERCENT,
            "daily_loss_so_far": max(0, -daily_pnl),
            "daily_status": (
                "PAUSED"
                if account["daily_loss_limit_hit"]
                else "ACTIVE"
            )
        },
        "trade_history": account["trade_history"][-10:][::-1]
    }

    with open(DASHBOARD_FILE, "w") as file:
        json.dump(dashboard_data, file, indent=4)

    print("\nDashboard data saved to dashboard.json.")


def run_bot():
    print("=" * 45)
    print("RE TRADE - CRYPTO TRADING BOT")
    print("=" * 45)

    print("Mode: PAPER TRADING")
    print("Live Trading: DISABLED")
    print("Leverage: DISABLED")

    try:
        account = load_state()

        print(
            f"\nPrevious Virtual Balance: "
            f"${account['balance']:.4f}"
        )

        print("\nConnecting to Kraken market data...")

        candles = get_market_data()
        analysis = analyze_market(candles)

        print("\n--- MARKET ANALYSIS ---")
        print(f"Time: {now()}")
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

        paper_trade(
            analysis["signal"],
            analysis["price"],
            account
        )

        save_state(account)
        save_dashboard(account, analysis)

        print("\nVirtual account saved to state.json.")
        print("Paper trading completed successfully.")
        print("No real trades were placed.")

    except Exception as error:
        print("\nBot error:")
        print(error)
        raise


if __name__ == "__main__":
    run_bot()
