# Project Overview

This project is a sophisticated, multi-component trading bot system named "AI Swarm Trading Bot". It leverages a "swarm" of AI agents to generate trading signals, which are then aggregated to form a consensus. This consensus is then used by Freqtrade instances to execute trades. The entire system is orchestrated using Docker Compose and includes monitoring via Prometheus and Grafana.

The core components are:

*   **AI Agents**: Python scripts that use large language models (like Anthropic's Claude) to analyze market data and generate trading signals (long, short, neutral) with a confidence score.
*   **Signal Aggregator**: A FastAPI application that collects signals from all AI agents. It uses a weighted consensus algorithm to determine the final trading signal, which it then publishes to a Redis message queue.
*   **Freqtrade Instances**: The project runs two instances of the Freqtrade trading bot, "aggressive" and "conservative", which subscribe to the consensus signals from Redis. They use a custom strategy called `AISwarmStrategy` to execute trades.
*   **Orchestration and Monitoring**: The entire system is managed with `docker-compose`. Monitoring is provided by Prometheus for metrics collection and Grafana for visualization. n8n is included for workflow automation.

# Building and Running

The project uses a `Makefile` to simplify common tasks.

## Initial Setup

1.  **Create Environment File**:
    ```bash
    cp .env.example .env
    ```
    Then, edit the `.env` file to add your API keys (e.g., `ANTHROPIC_API_KEY`, `EXCHANGE_API_KEY`) and other configurations.

2.  **Install Dependencies and Build Docker Images**:
    ```bash
    make setup
    ```

## Running the System

*   **Start all services in development mode**:
    ```bash
    make dev
    ```
*   **Stop all services**:
    ```bash
    make stop
    ```
*   **View logs**:
    ```bash
    make logs
    ```
*   **Run tests**:
    ```bash
    make test
    ```
*   **Clean up (removes all containers, volumes, and networks)**:
    ```bash
    make clean
    ```

# Development Conventions

*   **Coding Style**: The project uses `black` for code formatting and `flake8` for linting. You can run these tools with `make format` and `make lint`.
*   **Testing**: The project has a `tests` directory with unit and integration tests. Tests are written using `pytest`.
*   **Dependencies**: Python dependencies are managed in the `requirements.txt` file.
*   **Configuration**: Configuration is handled through a combination of `.env` files, YAML files (in the `config` directory), and JSON files (for Freqtrade strategies).
*   **AI Agents**: New AI agents can be added in the `agents` directory. The `example_market_analysis_agent.py` serves as a template.
*   **Freqtrade Strategy**: The core trading logic is in `strategies/AISwarmStrategy.py`. This is where you can modify how the bot reacts to consensus signals.
