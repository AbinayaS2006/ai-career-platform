# AI Career Platform

## Overview

AI Career Platform is an AI-powered career preparation platform that helps users improve resumes, practice technical interviews, track performance, manage preparation tasks, and receive career guidance from an AI assistant.

The platform combines Artificial Intelligence, Natural Language Processing, and Full-Stack Development to create a personalized interview preparation experience.

## Key Features

### Interview Practice

* Upload a resume and generate interview questions automatically
* Resume-based interview question generation
* Difficulty selection (Easy, Medium, Hard)
* Domain-based interviews (Frontend, Backend, AI/ML, Full Stack)
* Answer evaluation with score, strengths, weaknesses, and suggestions
* Follow-up interview questions
* Final interview performance report

### Resume ATS Analysis

* ATS compatibility scoring
* Keyword analysis
* Missing keyword detection
* Structure and formatting feedback
* Resume improvement suggestions

### Performance Tracking

* Track interview score history
* View performance statistics and trends
* Monitor preparation progress

### Task Management

* Create, update, complete, and delete preparation tasks
* Track task completion statistics

### AI Chat Assistant

* Career guidance and interview preparation
* Resume improvement suggestions
* Coding and technical assistance

## Tech Stack

### Backend

* Flask
* SQLAlchemy
* SQLite

### AI & NLP

* Ollama
* Llama 3
* PDFPlumber

### Frontend

* HTML
* CSS
* JavaScript

## Architecture

### Backend

The Flask backend is organized into:

* `app.py` – Application setup and configuration
* `routes/` – API endpoint handlers
* `services/` – Resume parsing and AI services
* `database.py` – Database models and schema definitions

### Database Models

* User
* Interview
* Performance
* ATSAnalysis
* Todo
* ChatHistory

## How It Works

### 1. Resume Upload and Parsing

Users upload PDF resumes. The system extracts text using PDFPlumber and identifies relevant skills and information.

### 2. Interview Question Generation

The AI generates interview questions based on the uploaded resume, selected domain, and difficulty level.

### 3. Answer Evaluation

User responses are evaluated by AI, providing scores, strengths, weaknesses, and improvement suggestions.

### 4. ATS Resume Analysis

The platform analyzes resumes for ATS compatibility and provides detailed feedback.

### 5. Career Guidance

Users can interact with the AI assistant for career advice, interview preparation, and technical guidance.

## Project Structure

```text
ai-career-platform/
│
├── backend/
│   ├── routes/
│   ├── services/
│   ├── database.py
│   └── app.py
│
├── frontend/
│
├── data/
│
├── requirements.txt
│
└── README.md
```

## Run Locally

### 1. Create Virtual Environment

```bash
python -m venv venv
```

### 2. Activate Environment

```bash
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Start Ollama

```bash
ollama run llama3
```

### 5. Run Application

```bash
python -m backend.app
```

### 6. Open Browser

```text
http://127.0.0.1:5000
```

## Future Improvements

* Voice-based AI interviewer
* Real-time interview simulation
* Advanced ATS scoring
* Multi-language support
* Personalized career roadmaps
* Cloud deployment
* Analytics dashboard

## Notes

* Full-stack AI-powered career preparation platform
* Modular architecture for easy scalability
* Supports interview preparation, ATS analysis, performance tracking, and career guidance
* Includes fallback mechanisms when AI services are unavailable
