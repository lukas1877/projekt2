# MarketBoard

A small, dependency-free stock market dashboard. It runs locally in your browser and loads quotes and company search results from Yahoo Finance's public endpoints. Data can be delayed and the upstream service may limit requests.

## Run

1. Install Python 3.9 or later.
2. From this folder, run `python main.py`.
3. Open `http://127.0.0.1:8000`.

## Install it like an app

While the server is running, open `http://127.0.0.1:8000` in Chrome or Edge. Use the browser's **Install MarketBoard** option (usually shown in the address bar or browser menu). It will open in its own window and keep its shell available offline; quotes and search still need the server and an internet connection. The app must be served from `localhost` or a secure HTTPS website for installation to be available.

For access from a phone or another computer, deploy the app and Python server to a host with HTTPS. Opening `127.0.0.1` on another device points to that device itself, not this computer.

Set the `PORT` environment variable to choose a different port. Your watchlist is saved in this browser using local storage. Quotes refresh every 90 seconds. The chart supports 1-day, 1-week, 1-month, and 1-year ranges, optional 20, 50, and 200 bar simple moving averages, and hover readouts. The News button loads current technology and finance headlines.

No account or API key is required. An internet connection is needed for market data. The dashboard does not place trades or provide investment advice.
