# Physical AI & Humanoid Robotics Chatbot

This is a Retrieval-Augmented Generation (RAG) chatbot designed to answer questions about the Physical AI & Humanoid Robotics textbook. The chatbot uses OpenAI's GPT models for natural language understanding and generation, Qdrant for vector search, and a PostgreSQL database for storing conversation history.

## Features

- **RAG-based Question Answering**: Answers questions based on the Physical AI & Humanoid Robotics textbook content
- **Voice Interface**: Supports voice input and output for hands-free interaction
- **Conversation History**: Maintains conversation history with both file-based and database storage
- **WebSocket Support**: Real-time communication through WebSocket connections
- **RESTful API**: HTTP endpoints for integration with other applications

## Architecture

```
┌─────────────────┐    ┌──────────────┐    ┌────────────────┐
│   User Input    │◄──►│  FastAPI App │◄──►│  RAG Engine    │
└─────────────────┘    └──────────────┘    └────────────────┘
                              │                   │
                     ┌────────▼────────┐    ┌─────▼──────────┐
                     │ Voice Interface │    │ Qdrant Cloud   │
                     └─────────────────┘    └────────────────┘
                              │
                     ┌────────▼────────┐
                     │   PostgreSQL    │
                     │  (History DB)   │
                     └─────────────────┘
```

## Setup Instructions

### Prerequisites

1. Python 3.8 or higher
2. PostgreSQL database (Neon Serverless recommended)
3. Qdrant Cloud account
4. OpenAI API key

### Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd chatbot
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file with your credentials:
   ```env
   OPENAI_API_KEY=your_openai_api_key
   QDRANT_URL=your_qdrant_cloud_url
   QDRANT_API_KEY=your_qdrant_api_key
   DATABASE_URL=your_postgresql_connection_string
   ```

4. Index the textbook content:
   ```bash
   python index_textbook.py
   ```

5. Run the chatbot server:
   ```bash
   python main.py
   ```

## API Endpoints

- `GET /` - Health check endpoint
- `POST /chat` - Send a message and receive a response
- `GET /sessions/{session_id}` - Retrieve conversation history
- `DELETE /sessions/{session_id}` - Delete a conversation session
- `WebSocket /ws` - Real-time WebSocket connection

## Usage Examples

### REST API

```bash
# Send a message
curl -X POST "http://localhost:8000/chat" \
     -H "Content-Type: application/json" \
     -d '{"message": "What is Physical AI?"}'
```

### Voice Interface

Run the voice interface module directly:
```bash
python voice_interface.py
```

## File Structure

```
chatbot/
├── main.py              # FastAPI application
├── rag_engine.py        # RAG implementation
├── index_textbook.py    # Textbook content indexer
├── voice_interface.py   # Voice input/output
├── database.py          # PostgreSQL interface
├── requirements.txt     # Python dependencies
├── .env                 # Environment variables (not included)
├── history/             # JSON files for conversation history
└── README.md            # This file
```

## Development

### Adding New Content

To add new content to the knowledge base:

1. Add the content to the appropriate markdown files in the textbook
2. Re-run the indexer: `python index_textbook.py`

### Extending Functionality

The chatbot is designed to be modular:

- Add new retrieval methods in `rag_engine.py`
- Extend the voice interface in `voice_interface.py`
- Modify the database schema in `database.py`
- Add new endpoints in `main.py`

## Deployment

For production deployment, consider:

1. Using a process manager like Gunicorn or Uvicorn
2. Setting up environment variables securely
3. Configuring SSL/TLS for secure communication
4. Implementing rate limiting and authentication
5. Monitoring and logging for observability

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.