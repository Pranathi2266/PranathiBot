# 🤖 PranathiBot – Agentic AI Personal Assistant

PranathiBot is an **Agentic AI-powered personal assistant** built using Python, LangGraph, and Groq. It goes beyond traditional chatbots by using an LLM-driven workflow to understand user queries, select appropriate tools, retrieve information, and generate intelligent responses.

The application supports document-based question answering, web search, conversation history, memory, and real-time streaming responses through an interactive web interface.
## 📸 Application Screenshots

### Main Chat Interface
![PranathiBot Chat Interface](images/Interface.png)

### Document-Based Question Answering
![Document Chat](images/flow.png)

### Archived Conversations
![Archived Conversations](images/archive.png)
## ✨ Features

- **Agentic AI Workflow:** Uses LangGraph to manage the chatbot workflow and tool execution.
- **AI-Powered Conversations:** Generates intelligent responses using Groq LLM.
- **Tool Integration:** Supports calculator, web search, document search, and memory tools.
- **Retrieval-Augmented Generation (RAG):** Upload PDF, DOCX, TXT, and MD files and ask questions based on their content.
- **Vector Database:** Uses ChromaDB to store and retrieve document embeddings.
- **Conversation Management:** Create, rename, pin, archive, share, and delete conversations.
- **Persistent Storage:** Uses SQLite to store conversations, messages, and memories.
- **Real-Time Streaming:** Displays AI responses as they are generated.
- **Interactive Web Interface:** Built using FastAPI, HTML, CSS, and JavaScript.
- **Checkpointing:** Uses LangGraph SQLite checkpointing to preserve graph state.

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Backend | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| LLM | Groq |
| AI Framework | LangChain |
| Agent Workflow | LangGraph |
| RAG | Retrieval-Augmented Generation |
| Vector Database | ChromaDB |
| Database | SQLite |
| Web Search | Tavily |
| Template Engine | Jinja2 |

## 🏗️ Project Architecture

```text
User
  |
  v
Web Interface
(HTML, CSS, JavaScript)
  |
  v
FastAPI Backend
  |
  v
LangGraph Agent
  |
  v
Groq LLM
  |
  v
Tool Selection
  |
  +----------------------+
  |          |           |
  v          v           v
Calculator  Web Search  Document Search
                         |
                         v
                      ChromaDB
  |
  v
SQLite Database
(Conversations, Messages, Memory)
  |
  v
Response Streaming
  |
  v
User Interface
```

## 📁 Project Structure

```text
PranathiBot/
│
├── templates/
│   ├── index.html
│   └── archive.html
│
├── uploads/
├── chroma_db/
├── data/
│
├── agent.py
├── app.py
├── database.py
├── rag.py
├── tools.py
│
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

*Note: `uploads/`, `chroma_db/`, `data/`, and `.env` are generated locally or contain private configuration and are excluded from GitHub.*

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Pranathi2266/PranathiBot.git
cd PranathiBot
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root directory.

Add your API keys:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
TAVILY_API_KEY=your_tavily_api_key
```

Replace the placeholder values with your own API keys.

- Groq API key: https://console.groq.com/
- Tavily API key: https://tavily.com/

### 5. Run the Application

```bash
uvicorn app:app --reload
```

Open your browser and visit:

```text
http://127.0.0.1:8000
```

## 🔍 How It Works

1. The user enters a query through the web interface.
2. FastAPI receives the request and passes it to the LangGraph agent.
3. The Groq LLM processes the query and determines whether a tool is required.
4. LangGraph routes the request to the appropriate tool when necessary.
5. Tools execute operations such as calculations, web searches, document retrieval, or memory access.
6. The agent uses the results to generate a response.
7. The response is streamed back to the user interface.
8. Conversation information is stored in SQLite for persistence.

## 🎯 Project Objective

The objective of PranathiBot is to develop an intelligent personal assistant that combines Large Language Models, agent workflows, tool integration, and Retrieval-Augmented Generation to provide a more capable and interactive AI experience.

## 🚀 Future Enhancements

- Enhanced long-term memory and personalized responses.
- Additional external API integrations.
- Improved document retrieval and context handling.
- More advanced agent planning and task execution.

## 👩‍💻 Author

**Pranathi Koppula**

B.Tech – Information Technology

GitHub: https://github.com/Pranathi2266

---

⭐ If you find this project interesting, consider giving it a star!
