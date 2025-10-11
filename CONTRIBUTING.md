# Contributing to US Bonds Fetcher

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Development Setup

1. Clone the repository:
```bash
git clone https://github.com/cgrenzel/us_bonds_fetcher.git
cd us_bonds_fetcher
```

2. Create a virtual environment:
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac
```

3. Install dependencies:
```bash
pip install -r requirements-dev.txt
```

4. Set up environment variables:
```bash
copy .env.example .env
# Edit .env with your API keys
```

## Running Tests

Run the full test suite:
```bash
pytest
```

Run with coverage:
```bash
pytest --cov=us_bonds_fetcher --cov-report=html
```

Run specific tests:
```bash
pytest tests/test_models.py
pytest tests/test_validation.py -v
```

## Code Style

This project follows PEP 8 guidelines. Use the provided tools:

```bash
# Format code
black src/ tests/

# Sort imports
isort src/ tests/

# Lint
flake8 src/ tests/

# Type check
mypy src/
```

## Adding New Features

1. Create a new branch:
```bash
git checkout -b feature/your-feature-name
```

2. Implement your feature following SOLID principles
3. Add tests with good coverage
4. Update documentation
5. Run tests and linters
6. Submit a pull request

## Adding New Data Sources

To add a new API data source:

1. Create a new client in `src/us_bonds_fetcher/clients/`
2. Inherit from `BaseAPIClient`
3. Implement required methods
4. Add data models if needed
5. Add validation logic
6. Create comprehensive tests
7. Update aggregator to use new source
8. Update documentation

## Testing Guidelines

- Write unit tests for all new code
- Aim for >80% code coverage
- Use pytest fixtures for common test data
- Mock external API calls
- Test edge cases and error conditions

## Documentation

- Update README.md for user-facing changes
- Add docstrings to all public methods
- Include type hints
- Provide usage examples

## Pull Request Process

1. Update CHANGELOG.md
2. Ensure all tests pass
3. Update documentation
4. Request review from maintainers

## Questions?

Open an issue on GitHub for questions or discussions.
