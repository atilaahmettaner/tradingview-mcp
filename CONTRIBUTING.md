# 🤝 Contributing to TradingMCP

Thank you for your interest in contributing to TradingMCP! This project aims to provide the best market analysis tools for AI assistants and traders.

## 🌟 Ways to Contribute

### 🐛 Report Bugs
- Found a bug? [Open an issue](https://github.com/atilaahmettaner/tradingview-mcp/issues/new)
- Include reproduction steps, expected vs actual behavior
- Provide system info (OS, Python version, UV version)

### 💡 Suggest Features
- Have an idea? [Create a feature request](https://github.com/atilaahmettaner/tradingview-mcp/issues/new)
- Explain the use case and expected benefit
- Consider implementation complexity

### 📝 Improve Documentation  
- Fix typos, improve clarity, add examples
- Update installation guides for new platforms
- Add troubleshooting scenarios

### 💻 Code Contributions
- Fix bugs, implement features, optimize performance
- Follow our coding standards and testing guidelines
- Submit pull requests with clear descriptions

## 🚀 Getting Started

### 1. Fork & Clone
```bash
# Fork the repository on GitHub
# Then clone your fork
git clone https://github.com/YOUR-USERNAME/tradingview-mcp.git
cd tradingview-mcp
```

### 2. Set Up Development Environment
```bash
# Install UV (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync

# Install development dependencies
uv sync --dev
```

### 3. Run Tests
```bash
# Run the test suite
uv run pytest

# Run linting
uv run ruff check

# Run type checking
uv run mypy src/
```

### 4. Test Your Changes
```bash
# Test the server locally
uv run python src/tradingview_mcp/server.py

# Test with MCP Inspector
uv run mcp dev src/tradingview_mcp/server.py

# Run integration tests
uv run python test_api.py
```

## 📋 Development Guidelines

### Code Style
- **Python Style:** Follow PEP 8 with our customizations
- **Linting:** Use Ruff for code formatting and linting
- **Type Hints:** Add type annotations for all new functions
- **Docstrings:** Document all public functions and classes

### Code Organization
```
src/tradingview_mcp/
├── server.py              # Main MCP server
├── core/                  # Core business logic
│   ├── services/         # Market data services
│   ├── utils/           # Utility functions
│   └── indicators/      # Technical indicators
└── __init__.py
```

### Naming Conventions
- **Functions:** `snake_case` (e.g., `get_market_snapshot`)
- **Classes:** `PascalCase` (e.g., `MarketAnalyzer`)
- **Constants:** `UPPER_SNAKE_CASE` (e.g., `DEFAULT_LIMIT`)
- **Files:** `snake_case.py` (e.g., `market_utils.py`)

## 🧪 Testing Standards

### Unit Tests
```python
# Example test structure
from tradingview_mcp.core.utils.validators import normalize_yahoo_symbol

def test_spot_gold_maps_to_futures():
    """Yahoo has no spot gold, so XAUUSD is quoted from GC=F"""
    assert normalize_yahoo_symbol("XAUUSD") == "GC=F"

def test_plain_symbol_is_uppercased():
    assert normalize_yahoo_symbol("aapl") == "AAPL"
```

### Integration Tests
```python
import asyncio
from tradingview_mcp.server import yahoo_price

def test_real_market_data():
    """Test with real market data (requires internet)"""
    result = asyncio.run(yahoo_price("AAPL"))

    # Should get real data
    assert result["symbol"] == "AAPL"
    assert isinstance(result["price"], (int, float))
```

### Test Coverage
- Aim for >80% code coverage
- Test both success and error paths
- Include edge cases and boundary conditions

## 📖 Documentation Standards

### Function Documentation
```python
def analyze_price_history(
    symbol: str,
    period: str = "6mo",
    interval: str = "1d"
) -> dict:
    """Analyze price history for a specific symbol.
    
    Fetches candles from Yahoo Finance and reports the price change,
    the highest price and the lowest price over the period.
    
    Args:
        symbol: Yahoo Finance symbol (e.g., "AAPL", "BTC-USD")
        period: History window (1mo, 3mo, 6mo, 1y, 2y)
        interval: Candle interval (1d or 1h)
        
    Returns:
        dict: Analysis results containing:
            - candles_analyzed: Integer count of candles used
            - change_pct: Float price change over the period, in percent
            - period_high: Highest price in the period
            - period_low: Lowest price in the period
            
    Raises:
        ValueError: If symbol format is invalid
        RuntimeError: If Yahoo Finance data is unavailable
        
    Examples:
        >>> analyze_price_history("AAPL", "6mo", "1d")
        {
            "candles_analyzed": 126,
            "change_pct": 8.42,
            "period_high": 237.49,
            "period_low": 196.21
        }
    """
```

### README Updates
- Keep installation instructions current
- Update feature lists when adding capabilities
- Include new usage examples
- Maintain troubleshooting section

## 🔍 Code Review Process

### Before Submitting PR:
1. **Self Review:**
   - Run all tests locally
   - Check code formatting with Ruff
   - Verify type hints with MyPy
   - Test edge cases manually

2. **PR Description:**
   ```markdown
   ## Summary
   Brief description of changes

   ## Changes Made
   - Added a new backtest strategy
   - Fixed bug in Bollinger Band calculation
   - Updated documentation

   ## Testing
   - [ ] Unit tests pass
   - [ ] Integration tests pass  
   - [ ] Manual testing completed
   - [ ] Documentation updated

   ## Breaking Changes
   None / List any breaking changes
   ```

### Review Criteria:
- **Functionality:** Does it work as intended?
- **Performance:** No significant slowdowns
- **Security:** No sensitive data exposure
- **Maintainability:** Clean, readable code
- **Documentation:** Proper docs and examples

## 🚀 Release Process

### Version Numbering
We follow [Semantic Versioning](https://semver.org/):
- **Major (X.0.0):** Breaking changes
- **Minor (0.X.0):** New features, backward compatible
- **Patch (0.0.X):** Bug fixes, backward compatible

### Release Checklist:
1. Update version in `pyproject.toml`
2. Update CHANGELOG.md
3. Run full test suite
4. Create release tag
5. Update documentation
6. Announce in community channels

## 🏆 Recognition

### Contributors Hall of Fame
We recognize valuable contributions:
- Code contributors in AUTHORS.md
- Documentation improvements acknowledged
- Bug reporters credited in release notes
- Feature requesters mentioned in changelogs

### Contribution Levels:
- 🥉 **Bronze:** 1-5 merged PRs
- 🥈 **Silver:** 6-15 merged PRs  
- 🥇 **Gold:** 16+ merged PRs or major features
- 💎 **Diamond:** Core maintainers

## 📞 Getting Help

### Development Questions:
1. **Check existing issues** for similar questions
2. **GitHub Discussions** for general development chat
3. **Discord/Slack** for real-time help (if available)
4. **Email maintainers** for sensitive issues

### Common Questions:
- **How to debug API rate limits?** Use MCP Inspector with verbose logging
- **Performance optimization?** Focus on reducing API calls and caching

## 🎯 Project Goals

### Short-term (Q1 2025):
- [ ] Implement advanced pattern recognition
- [ ] Improve error handling and fallbacks
- [ ] Add comprehensive test suite

### Long-term (2025):
- [ ] Real-time WebSocket data feeds
- [ ] Custom indicator framework
- [ ] Portfolio tracking capabilities
- [ ] Advanced backtesting tools

## 📜 Code of Conduct

### Our Standards:
- **Be respectful** to all contributors
- **Be inclusive** - welcome newcomers
- **Be constructive** in feedback
- **Be patient** with learning curves

### Unacceptable Behavior:
- Harassment or discrimination
- Trolling or inflammatory comments
- Spam or off-topic discussions
- Sharing proprietary trading strategies without permission

---

**Thank you for contributing to TradingMCP! Together, we're building the future of AI-powered market analysis. 🚀📈**
