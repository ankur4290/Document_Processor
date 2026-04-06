# Async Document Processor

A full-stack, event-driven application that asynchronously processes, summarizes, and extracts insights from uploaded documents using a robust real-time architecture.

## Features
- **Real-Time Progress Tracking**: Uses WebSockets to stream granular processing progress directly to a responsive React frontend.
- **Asynchronous Background Workers**: Offloads heavy text-extraction and NLP algorithms to Celery workers backed by Redis.
- **Intelligent Text Analytics**: Implements a highly efficient, dependency-free *TextRank-lite* extractive summarization algorithm and acronym-targeted keyword generation.
- **Persistent Storage**: Utilizes PostgreSQL to reliably maintain document metadata, extraction outputs, and processing queue states.
- **Modern UI**: A sleek, dark-themed glassmorphism frontend built natively with React and Vite.

## Technology Stack
- **Backend API**: FastAPI, SQLAlchemy, PostgreSQL, Python WebSockets
- **Background Engine**: Celery, Redis, PyPDF2
- **Frontend**: React, Vite, React Router DOM

## Local Setup & Installation

### 1. Database & Cache Services
Ensure you have a local **PostgreSQL** instance running and create a database named `docprocessor`. 
For the message broker, spin up a local **Redis** instance (easily done via Docker):
```bash
docker run -p 6379:6379 -d redis
```

### 2. Backend Initialization
Open a terminal in the `backend/` directory, install the Python environment dependencies, and start the main FastAPI server:
```bash
cd backend
pip install fastapi uvicorn sqlalchemy psycopg2 celery redis PyPDF2 python-multipart
python -m uvicorn main:app --reload
```

### 3. Background Celery Worker
Open a *second* terminal in the `backend/` directory to launch the background worker that handles the actual PDF cracking. 
*(Note: `--pool=solo` is utilized for Windows compatibility to bypass multi-processing fork constraints).*
```bash
cd backend
python -m celery -A worker.celery_app worker --pool=solo --loglevel=info
```

### 4. Frontend Application
Open a *third* terminal in the `frontend/` directory, install the Node dependencies, and start the Vite development server:
```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173/` in your browser to interact with the dashboard, upload PDF files, and watch the real-time text extraction pipeline in action!
