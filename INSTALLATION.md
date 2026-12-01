# 🛠️ Installation Guide - TradingMCP

> ☁️ **This is the self-hosting guide (free, MIT).** Prefer to skip the setup entirely? [**TradingMCP**](https://tradingmcp.ai/?utm_source=github&utm_medium=readme&utm_content=installation), the hosted version of this server, gives you these tools in your AI app. In Claude, Cursor or Grok, add `https://mcp.tradingmcp.ai/mcp` as a connector and sign in: no key to paste. ChatGPT, Copilot and other MCP clients connect with a private link. From $9/mo with a 14-day money-back guarantee; self-hosting stays free.

## Prerequisites

- **Python 3.10-3.13**
- **UV Package Manager** (for dependency management)
- **Git** (to install the server from this repository)
- **Claude Desktop or Codex** (for MCP integration)
- **Internet Connection** (for market data access)

> The tradingview-mcp-server package on PyPI is an earlier release with a different tool set. Install from this repository until a new package is published.

## Step-by-Step Installation

### 1. Install UV Package Manager

UV is a fast Python package manager that handles all dependencies automatically.

#### Option 1: Using Homebrew (macOS - Recommended):
```bash
brew install uv
```

#### Option 2: Direct Installation:

**On macOS/Linux:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**On Windows:**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

#### Verify Installation:
```bash
uv --version
```

### 2. Configure Your MCP Client

#### Codex Plugin

This repository includes mcp-only Codex plugin metadata:

- `.codex-plugin/plugin.json`
- `.codex-mcp.json`

The bundled Codex MCP configuration runs the server from this repository:

```json
{
  "mcpServers": {
    "tradingview": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/atilaahmettaner/tradingmcp",
        "tradingview-mcp"
      ]
    }
  }
}
```

After enabling the plugin in Codex, restart Codex so the MCP server is loaded in the next session.

Depending on your Codex version, `codex mcp list` may show registered MCP servers. To verify tool availability, start a fresh Codex session and ask it to show the available TradingMCP tools.

#### Claude Desktop

#### Find Claude Desktop Config File:

**macOS:**
```
~/Library/Application Support/Claude/claude_desktop_config.json
```

**Windows:**
```
%APPDATA%\Claude\claude_desktop_config.json
```

**Linux:**
```
~/.config/Claude/claude_desktop_config.json
```

#### Add MCP Server Configuration:

Open the config file and add this configuration:

```json
{
  "mcpServers": {
    "tradingview-mcp": {
      "command": "uv",
      "args": [
        "tool",
        "run",
        "--from",
        "git+https://github.com/atilaahmettaner/tradingmcp",
        "tradingview-mcp"
      ]
    }
  }
}
```

**If you already have other MCP servers configured:**
```json
{
  "mcpServers": {
    "existing-server": {
      "command": "...",
      "args": ["..."]
    },
    "tradingview-mcp": {
      "command": "uv",
      "args": [
        "tool",
        "run",
        "--from",
        "git+https://github.com/atilaahmettaner/tradingmcp",
        "tradingview-mcp"
      ]
    }
  }
}
```

### 3. Restart Claude Desktop

After adding the configuration:
1. **Completely quit Claude Desktop**
2. **Restart the application**
3. **Wait for initialization** (first startup may take 30-60 seconds)

### 4. Verify Installation

Ask Claude:
```
"Can you show me the available TradingMCP tools?"
```

You should see tools like:
- `yahoo_price`
- `market_snapshot`
- `backtest_strategy`
- `smart_money_analysis`
- `stock_options_chain`

## Windows-Specific Installation Steps

### Step-by-Step for Windows Users:

1. **Install UV Package Manager:**
   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```

2. **Clone the Repository:**
   ```powershell
   git clone https://github.com/atilaahmettaner/tradingview-mcp.git
   cd tradingview-mcp
   ```

3. **Install Dependencies:**
   ```powershell
   uv sync
   ```

4. **Find Your Claude Desktop Config:**
   - Press `Win + R`, type `%APPDATA%\Claude` and press Enter
   - Create or edit `claude_desktop_config.json`

5. **Add Configuration (Replace YOUR_USERNAME):**
   ```json
   {
     "mcpServers": {
       "tradingview-mcp-local": {
         "command": "C:\\Users\\YOUR_USERNAME\\tradingview-mcp\\.venv\\Scripts\\python.exe",
         "args": ["C:\\Users\\YOUR_USERNAME\\tradingview-mcp\\src\\tradingview_mcp\\server.py"],
         "cwd": "C:\\Users\\YOUR_USERNAME\\tradingview-mcp"
       }
     }
   }
   ```

6. **Get Your Actual Path:**
   ```powershell
   pwd  # Shows current directory - copy this path
   ```

7. **Restart Claude Desktop and Test!**

## Alternative Installation Methods

### Method 2: Local Development Setup

If you want to modify the code or run it locally:

```bash
# Clone the repository
git clone https://github.com/atilaahmettaner/tradingview-mcp.git
cd tradingview-mcp

# Install dependencies
uv sync

# Test the server
uv run python src/tradingview_mcp/server.py
```

#### Claude Desktop Config for Local Setup:

**Windows (Recommended - Direct Python Path):**
```json
{
  "mcpServers": {
    "tradingview-mcp-local": {
      "command": "C:\\Users\\YourUsername\\tradingview-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\YourUsername\\tradingview-mcp\\src\\tradingview_mcp\\server.py"],
      "cwd": "C:\\Users\\YourUsername\\tradingview-mcp"
    }
  }
}
```

**macOS/Linux (Using UV):**
```json
{
  "mcpServers": {
    "tradingview-mcp-local": {
      "command": "uv",
      "args": ["run", "python", "src/tradingview_mcp/server.py"],
      "cwd": "/path/to/your/tradingview-mcp"
    }
  }
}
```

**Note for Windows Users:** Replace `YourUsername` with your actual Windows username and adjust the path accordingly. The direct Python path approach is more reliable on Windows.

### Method 3: Python Virtual Environment

If you prefer traditional Python environments:

**Windows:**
```powershell
# Clone repository
git clone https://github.com/atilaahmettaner/tradingview-mcp.git
cd tradingview-mcp

# Create virtual environment
python -m venv .venv
.\.venv\Scripts\activate

# Install dependencies
pip install -e .

# Run server
python src/tradingview_mcp/server.py
```

**macOS/Linux:**
```bash
# Clone repository
git clone https://github.com/atilaahmettaner/tradingview-mcp.git
cd tradingview-mcp

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e .

# Run server
python src/tradingview_mcp/server.py
```

**Claude Desktop Configuration:**
```json
{
  "mcpServers": {
    "tradingview-mcp-venv": {
      "command": "C:\\Users\\YourUsername\\tradingview-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\YourUsername\\tradingview-mcp\\src\\tradingview_mcp\\server.py"],
      "cwd": "C:\\Users\\YourUsername\\tradingview-mcp"
    }
  }
}
```

## Testing Your Installation

### Basic Functionality Test

Ask Claude these questions to verify everything works:

1. **Market Overview:**
   ```
   "How are the markets doing right now?"
   ```

2. **Price Quote:**
   ```
   "What is Apple's stock price?"
   ```

3. **Backtest:**
   ```
   "Backtest an RSI strategy on BTC-USD over the last year"
   ```

### Expected Results

You should get detailed responses with:
- ✅ Index, crypto and FX levels with the day's change (`market_snapshot`)
- ✅ A quote with change percent and 52-week range (`yahoo_price`)
- ✅ Backtest metrics such as total return, win rate, Sharpe ratio and max drawdown (`backtest_strategy`)

## Troubleshooting

### Issue 1: "Command not found: uv"

**Solution:** UV is not installed or not in PATH

**Windows:**
```powershell
# Re-run UV installation
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Check if uv is in PATH
uv --version

# If not found, add to PATH manually:
# 1. Open System Properties → Environment Variables
# 2. Add C:\Users\YourUsername\.local\bin to PATH
# 3. Restart PowerShell/Command Prompt
```

**macOS/Linux:**
```bash
# Re-run UV installation
curl -LsSf https://astral.sh/uv/install.sh | sh

# Add to PATH (if needed)
export PATH="$HOME/.cargo/bin:$PATH"
```

### Issue 2: Claude doesn't see the MCP server

**Solution:** Configuration or restart issue
1. Check JSON syntax in config file
2. Ensure proper file path
3. Restart Claude Desktop completely
4. Wait 30-60 seconds for initialization

### Issue 3: "No data found" errors

**Solution:** Symbol or API token issue
- Use Yahoo Finance symbols (e.g., "AAPL", "BTC-USD", "EURUSD=X", "^GSPC", "THYAO.IS")
- Write crypto as "BTC-USD", not "BTCUSDT"
- `financial_news` and `market_sentiment` need `MARKETAUX_API_TOKEN` (see [Advanced Configuration](#advanced-configuration))
- Outside market hours a quote is the last close

### Issue 4: Slow responses

**Solution:** Normal behavior for first requests
- First request may take 10-30 seconds (warming up)
- Subsequent requests are much faster

### Issue 5: Permission errors

**Solution:** Directory or file permissions

**Windows:**
```powershell
# Run PowerShell as Administrator and check permissions
# Ensure your user has full control over the project directory
icacls "C:\Users\YourUsername\tradingview-mcp" /grant "%USERNAME%":(F) /T

# If using Windows Defender, add exclusion for the project folder
```

**macOS/Linux:**
```bash
# Fix permissions
chmod +x ~/.local/bin/uv
chmod -R 755 ~/path/to/tradingview-mcp
```

## Performance Optimization

### Best Practices:
1. **Cache requests** - Avoid rapid repeated requests
2. **News and sentiment are cached for 4 hours** - A second question about the same symbol does not call Marketaux again
3. **Start backtests on daily data** - `1h` backtests load many more bars than `1d` and take longer

## Advanced Configuration

### News and Sentiment Token:

`financial_news` and `market_sentiment` need a [Marketaux](https://www.marketaux.com/) API token. Set it in the `env` block:

```json
{
  "mcpServers": {
    "tradingview-mcp": {
      "command": "uv",
      "args": [
        "tool",
        "run", 
        "--from",
        "git+https://github.com/atilaahmettaner/tradingmcp",
        "tradingview-mcp"
      ],
      "env": {
        "MARKETAUX_API_TOKEN": "your_token_here"
      }
    }
  }
}
```

### Development Mode:
```json
{
  "mcpServers": {
    "tradingview-mcp-dev": {
      "command": "uv",
      "args": ["run", "mcp", "dev", "src/tradingview_mcp/server.py"],
      "cwd": "/path/to/tradingview-mcp"
    }
  }
}
```

## Getting Help

1. **Check the logs:** Claude Desktop → Settings → Developer → View Logs
2. **GitHub Issues:** [Report bugs here](https://github.com/atilaahmettaner/tradingview-mcp/issues)
3. **Documentation:** [Main README](README.md)
4. **Test locally:** Use `uv run python src/tradingview_mcp/server.py` to debug

---

**Happy Trading! 📈**
