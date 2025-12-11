# Medellin Travel Agent

A multi-agent AI system designed to act as your personal travel expert for Medellín, Colombia. This application leverages a graph of specialized agents to understand your travel preferences, gather real-time information, and generate personalized itineraries complete with maps, weather forecasts, and even music playlists.

## 🚀 Features

- **Multi-Agent Architecture**: Orchestrated using LangGraph to separate concerns:
  - **Gather Agent**: Converses with you to understand your trip details (dates, interests, budget).
  - **Tool Agent**: Executes specialized tasks like checking weather, calculating travel times, and searching the web.
  - **Response Agent**: Compiles all information into a beautiful, structured itinerary.
- **RAG (Retrieval Augmented Generation)**: Uses a local knowledge base of curated PDF guides about Medellín to provide accurate, verified recommendations.
- **Real-time Tools**:
  - **Weather**: Forecasts for your trip dates.
  - **Routing**: Travel time calculations and optimization.
  - **Maps**: Generates custom Google Maps links for your daily routes.
  - **Spotify**: Creates playlists based on the "vibe" of your trip genres.
- **Interactive UI**: Built with Chainlit for a smooth chat experience.
- **Observability**: Integrated with Langfuse for tracing and debugging agent interactions.
- **MCP Integration**: Uses the Model Context Protocol (MCP) for standardized search and fetch operations.

## 🛠️ Tech Stack

### Core Frameworks

- **Python 3.12**: Core programming language.
- **LangChain & LangGraph**: For building the stateful multi-agent workflow.
- **Chainlit**: For the interactive chat interface.
- **FastMCP**: Implements the Model Context Protocol server.

### AI & Data

- **Google Gemini**: The underlying LLM powering the agents (`langchain-google-genai`).
- **Weaviate**: Vector database for storing and retrieving context from PDF documents.
- **RAG**: Ingests local PDF guides for grounded answers.

### Tools & APIs

- **GraphHopper API**: For geocoding and routing/travel time calculations.
- **Weather API**: For real-time weather forecasts.
- **Spotify API**: For generating travel playlists.
- **Google & DuckDuckGo**: For web search capabilities.

### Infrastructure & DevOps

- **Docker & Docker Compose**: For containerization and orchestration.
- **uv**: Blazing fast Python package manager.
- **Langfuse**: For LLM observability and trace management.

## 📂 Project Structure

```
├── back-end/               # Main application logic
│   ├── src/
│   │   ├── modules/        # Agents, tools, and graph logic
│   │   ├── config/         # Configuration and prompts
│   │   └── documents/      # PDF knowledge base
│   ├── app.py              # Chainlit entry point
│   └── Dockerfile
├── mcp/                    # Model Context Protocol server
│   ├── modules/            # Search and fetch logic
│   └── main.py             # MCP server entry point
└── docker-compose.yml      # Service orchestration
```

## ⚡ Getting Started

### Prerequisites

- Docker and Docker Compose installed.
- API Keys for:
  - Google Gemini
  - GraphHopper
  - Spotify (Client ID & Secret)
  - Langfuse (optional, for tracing)

### Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/felipeqf/medellin_travel_agent.git
   cd medellin_travel_agent
   ```

2. **Configure Environment Variables**
   Create a `.env` file in the `back-end` directory with your API keys:

   ```env
   GOOGLE_API_KEY=your_key_here
   GRAPHHOPPER_API_KEY=your_key_here
   SPOTIFY_CLIENT_ID=your_key_here
   SPOTIFY_CLIENT_SECRET=your_key_here
   LANGFUSE_PUBLIC_KEY=...
   LANGFUSE_SECRET_KEY=...
   ```

3. **Run with Docker Compose**

   ```bash
   docker-compose up --build
   ```

4. **Access the App**
   Open your browser and navigate to `http://localhost:8000` to start planning your trip!
