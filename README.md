# Async Document Processor

This project is a simple full-stack application where users can upload documents and track their processing status.

The main goal of this project was to build an asynchronous workflow using FastAPI, Celery, Redis and React.

## Features

* Upload one or more documents
* Background processing using Celery workers
* Track job status (Queued, Processing, Completed, Failed)
* View processed output
* Edit and finalize results
* Retry failed jobs
* Export data as JSON and CSV

## Tech Stack

### Backend

* FastAPI
* PostgreSQL
* Celery
* Redis

### Frontend

* React (TypeScript)

## How to Run

### 1. Start Redis

Using Docker:

```
docker run -p 6379:6379 -d redis
```

### 2. Backend

```
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

### 3. Celery Worker

Open another terminal:

```
cd backend
python -m celery -A worker worker --pool=solo --loglevel=info
```

### 4. Frontend

```
cd frontend
npm install
npm run dev
```

Open in browser:
http://localhost:5173

## How It Works

1. User uploads a document
2. A job is created and stored in the database
3. Celery worker picks up the job and processes it in background
4. Redis is used to send progress updates
5. Frontend shows live status updates
6. User can review, edit and finalize the result
7. Final data can be exported

## Notes

* Processing logic is simple and partly mocked
* Focus was on async workflow and system design
* Redis is used for both Celery and progress updates

## Limitations

* No authentication implemented
* File storage is local
* Not optimized for very large files

## Future Improvements

* Add authentication
* Improve UI/UX
* Better handling of large files
* Add cancellation support
