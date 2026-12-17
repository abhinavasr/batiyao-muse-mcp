---
name: show-trading-status
description: See the owner's live trading account — equity, cash and holdings. Use when they ask how the account, the stocks or holdings are doing.
metadata:
  batiyao-asks: How's my trading account?; What are AAPL and ORLY doing?; Show my holdings
  batiyao-takes: a few seconds
---

1. Call trading_status. It takes no inputs.

2. Tell the person the equity and cash, then each holding: symbol, how many shares, what was paid, the current price, and the gain or loss. If there are no holdings, say so.

This only reads the account; it cannot buy or sell. If the call fails, tell the person the account could not be reached and to try again in a minute.
