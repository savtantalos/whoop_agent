# Whoop Agent

A Python agent for interacting with Whoop data and APIs.

## Installation

### From Source

```bash
git clone https://github.com/savtantalos/whoop_agent.git
cd whoop_agent
pip install -e .
```

### Development Installation

```bash
pip install -e ".[dev]"
```

## Usage

```python
# Example usage will be added here
```

## Configuration

Create a `.env` file in the project root with your configuration:

```env
# Anthropic Claude API
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here

# LangGraph/LangChain
LANGCHAIN_API_KEY=your_langchain_api_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=whoop-agent

# Whoop API (if applicable)
WHOOP_CLIENT_ID=your_whoop_client_id_here
WHOOP_CLIENT_SECRET=your_whoop_client_secret_here
```

## Development

### Running Tests

```bash
pytest
```

### Code Formatting

```bash
black .
```

### Linting

```bash
ruff check .
```

### Type Checking

```bash
mypy .
```

## License

MIT License

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
