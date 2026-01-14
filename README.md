# MCP Weather Service (Python)

A Model Context Protocol (MCP) server implementation in Python that provides weather forecast and alerts using the National Weather Service (NWS) API. This server uses **Streamable HTTP** transport, the production-recommended transport for MCP servers.

## Overview

This project demonstrates best practices for building production-ready MCP servers in Python:
- **Streamable HTTP Transport**: Modern, scalable transport (replaces legacy SSE)
- **Stateless Architecture**: Horizontal scalability for cloud deployments
- **SOLID Principles**: Clean, maintainable code structure
- **Test-Driven Development**: Comprehensive test suite with 70%+ coverage
- **Caching Layer**: Reduces API calls with intelligent TTL-based caching
- **Error Handling**: Robust error handling with custom exception hierarchy

## Features

- **Weather Alerts**: Get active weather alerts for any US state
- **Weather Forecasts**: Get detailed forecasts using latitude/longitude coordinates
- **Streamable HTTP Transport**: Production-recommended MCP transport
- **Stateless & Scalable**: JSON responses, no session state
- **Health Monitoring**: Built-in `/health` endpoint
- **Developer Ready**: CORS enabled for easy connection with inspector tools
- **Docker Support**: Fully containerized with health checks
- **Async Architecture**: Built with `httpx` and `starlette` for high performance

## Prerequisites

- Python 3.10+ (tested with 3.10-3.13)
- `uv` (recommended) or `pip`
- Docker (optional)

## Installation

### Local Development

1. Clone the repository and navigate to the project directory

2. Install dependencies:
   ```bash
   uv venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   uv pip install -e ".[dev]"
   ```

3. Run the server:
   ```bash
   python -m mcp_server.server
   # OR with uvicorn directly
   uvicorn mcp_server.server:app --port 8000
   ```

   The server will start on `http://localhost:8000`
   - MCP endpoint: `http://localhost:8000/mcp`
   - Health check: `http://localhost:8000/health`

### Docker

1. Build the image:
   ```bash
   docker build -t mcp-weather-service .
   ```

2. Run the container:
   ```bash
   docker run -p 8000:8000 mcp-weather-service
   ```

3. Or use docker-compose:
   ```bash
   docker-compose up
   ```

## Usage

### Connect via MCP Inspector

> [!IMPORTANT]
> Use the **`/mcp`** endpoint for MCP Inspector, not `/health`.
> The `/health` endpoint is for monitoring tools only.

```bash
# Correct ✅
npx @modelcontextprotocol/inspector http://localhost:8000/mcp

# Wrong ❌ - will not work
npx @modelcontextprotocol/inspector http://localhost:8000/health
```

The inspector will show two available tools:
- `get_alerts(state: str)` - Get weather alerts for a US state
- `get_forecast(latitude: str, longitude: str)` - Get forecast for coordinates

### Example Tool Calls

**Get Alerts:**
```json
{
  "name": "get_alerts",
  "arguments": {
    "state": "CA"
  }
}
```

**Get Forecast:**
```json
{
  "name": "get_forecast",
  "arguments": {
    "latitude": "39.7456",
    "longitude": "-97.0892"
  }
}
```

## Testing

Run the comprehensive test suite:

```bash
# Run all tests with coverage
pytest tests/ -v --cov=mcp_server --cov-report=html

# Run specific test file
pytest tests/test_weather.py -v

# Quick test run
pytest tests/ -v
```

## Architecture

The project follows SOLID principles with clear separation of concerns:

```
mcp_server/
├── __init__.py
├── server.py          # MCP server with Streamable HTTP transport
├── weather.py         # Weather service (Repository, Strategy patterns)
├── cache.py           # Generic caching layer (Decorator pattern)
└── exceptions.py      # Custom exception hierarchy

tests/
├── conftest.py        # Pytest fixtures
├── test_cache.py      # Cache unit tests
└── test_weather.py    # Weather service tests
```

### Key Components

- **WeatherClient**: Repository pattern for HTTP communication
- **WeatherFormatter**: Strategy pattern for data formatting
- **Weather**: Main service orchestrating client, cache, and formatter
- **Cache**: Generic TTL-based caching (5-minute default)

## Configuration

Create a `.env` file (see `.env.example`):

```env
LOG_LEVEL=INFO
CACHE_TTL=300  # 5 minutes
PORT=8000
HOST=0.0.0.0
```

## Development

### Project Structure

- Uses `pyproject.toml` for dependency management
- Compatible with `uv`, `pip`, and other modern Python tools
- Async/await throughout for non-blocking I/O
- Type hints for better code quality

### Code Quality

- **Linting**: Uses Python type hints
- **Testing**: pytest with asyncio support
- **Coverage**: Target 70%+ code coverage
- **Documentation**: Comprehensive docstrings

## What's New in v0.2.0

### Transport Migration: SSE → Streamable HTTP

- ✅ Migrated from SSE transport to Streamable HTTP (production-recommended)
- ✅ Endpoint changed: `/sse` → `/mcp`
- ✅ Stateless mode with JSON responses for horizontal scalability
- ✅ Added health check endpoint at `/health`

### Architecture Improvements

- ✅ Applied SOLID principles with Repository, Strategy, Decorator patterns
- ✅ Implemented comprehensive caching layer (5-min TTL)
- ✅ Enhanced error handling with custom exception hierarchy
- ✅ Structured logging throughout

### Testing & Quality

- ✅ Added comprehensive test suite (23 tests, 70%+ coverage)
- ✅ Test-driven development approach
- ✅ Mocked external dependencies

### Infrastructure

- ✅ Updated to Python 3.10+ (broader compatibility)
- ✅ Enhanced Dockerfile with health checks
- ✅ Improved docker-compose configuration
- ✅ Environment variable support

## Troubleshooting

**Server not starting?**
- Ensure port 8000 is not in use: `lsof -i :8000`
- Check Python version: `python --version` (should be 3.10+)

**Tests failing?**
- Install dev dependencies: `uv pip install -e ".[dev]"`
- Clear pytest cache: `rm -rf .pytest_cache`

**MCP Inspector not connecting?**
- Verify server is running: `curl http://localhost:8000/health`
- Check endpoint URL: must be `http://localhost:8000/mcp`

## License

MIT License - See LICENSE file for details

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request
