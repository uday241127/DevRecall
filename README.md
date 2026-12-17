# DevRecall

An AI-powered debugging assistant that learns from past debugging experiences using persistent memory.

DevRecall combines Google's Gemini with Hindsight to help developers diagnose errors, retrieve previously successful solutions, and avoid repeating failed approaches.

## Features

- **AI-Powered Debugging** — Analyze errors and generate actionable solutions.
- **Persistent Memory** — Retain debugging experiences across sessions.
- **Semantic Retrieval** — Retrieve relevant historical incidents even when error messages differ.
- **Feedback Loop** — Record successful and unsuccessful debugging attempts.
- **Memory Comparison** — Compare AI-generated solutions with and without historical context.
- **Analytics Dashboard** — Track incidents, resolution rates, and error categories.
- **Searchable History** — Search previously recorded debugging attempts.

## How It Works

```mermaid
flowchart TD
    A[Error Input] --> B[FastAPI Backend]
    B --> C{Memory Enabled?}
    C -->|Yes| D[Hindsight Recall]
    D --> E[Relevant Debugging Experiences]
    E --> F[Gemini AI]
    C -->|No| F
    F --> G[Generated Solution]
    G --> H[Developer Feedback]
    H --> I[Hindsight Retain]
    H --> J[SQLite Analytics]
    I --> D
```

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Language Model | Gemini 3.5 Flash Lite |
| Memory Engine | Hindsight |
| Database | SQLite |
| Data Validation | Pydantic |
| ASGI Server | Uvicorn |

## Hindsight Integration

DevRecall uses two core Hindsight operations to build a persistent knowledge base.

### Retain

Stores debugging experiences, including:

- Error messages
- Runtime environments
- Attempted solutions
- Successful and failed outcomes

### Recall

Retrieves semantically relevant experiences and supplies them to Gemini as additional context during diagnosis.

This enables the assistant to generate recommendations informed by previous team experiences without retraining the underlying model.

## Example

### Previous Experience

A developer encounters a missing `matplotlib` dependency inside a Docker container.

| Attempt | Outcome |
|---------|---------|
| Installing matplotlib on the host machine | Failed |
| Updating requirements.txt and rebuilding the Docker image | Worked |

### New Incident

Another developer encounters:

```text
ModuleNotFoundError: No module named 'pandas'
```

DevRecall can retrieve the previous Docker incident and recommend updating the container dependencies while accounting for the previously failed host installation.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/uday241127/DevRecall.git
cd DevRecall
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

```env
GEMINI_API_KEY=your_gemini_api_key
HINDSIGHT_API_KEY=your_hindsight_cloud_api_key
HINDSIGHT_BANK=devrecall
HINDSIGHT_URL=https://api.hindsight.ai
```

Obtain API credentials from:

- [Google AI Studio](https://aistudio.google.com/apikey)
- [Hindsight Cloud](https://ui.hindsight.ai/)

Create a Hindsight memory bank and update the bank ID accordingly.

### 5. Run the application

```bash
uvicorn dashboard:app --reload
```

Open http://127.0.0.1:8000 in your browser.

## Project Structure

| File | Description |
|------|-------------|
| `app.py` | Core backend and Hindsight integration |
| `llm.py` | Gemini API integration and prompt engineering |
| `dashboard.py` | Dashboard backend and analytics |
| `dashboard.html` | Interactive debugging dashboard |
| `index.html` | Original debugging interface |
| `requirements.txt` | Python dependencies |

## Analytics

The dashboard provides insights into:

- Total recorded incidents
- Successful and failed attempts
- Historical resolution percentage
- Error category distribution
- Recent debugging activity

Hindsight manages semantic memory, while SQLite stores structured analytics locally.

## Future Improvements

- GitHub repository integration
- IDE extensions
- Automated stack trace analysis
- Multi-team memory management
- Interactive memory relationship graphs

## Security

- Keep API keys in environment variables.
- Never commit `.env` files to version control.
- Remove sensitive information from error logs before submission.
- Run the application locally in a trusted environment.