RegIntel AI
AI Regulatory Change & Compliance Copilot
Technology Stack
Frontend: Angular 21
Backend: Python 3.12, FastAPI
Database: SQLite
Local LLM: Ollama, Qwen 4B
PDF Processing: PyPDF
Features
Regulatory PDF ingestion
Offline regulatory library
Obligation extraction and source traceability
Policy and control mapping
Compliance gap analysis
Severity classification
Evidence confidence scoring
Regulatory deadline tracking
AI-assisted policy amendments
Numerical hallucination detection
Deterministic fallback
Compliance officer review
Audit history
Duplicate document prevention
Interactive compliance dashboard
Backend Setup
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
ollama pull qwen:4b
python -m uvicorn main:app --port 8000
Ensure the local Ollama service is running.
Frontend Setup
cd frontend
npm ci
npx ng serve --port 4200 --proxy-config proxy.conf.json
Application URLs
Frontend: http://localhost:4200
Backend Swagger: http://localhost:8000/docs
Limitations
This is a hackathon MVP using mock internal policies, controls, synthetic PDFs and curated regulatory summaries. AI-generated amendments require human verification. Evidence confidence scores are heuristic rather than statistically calibrated probabilities.
No paid AI APIs or external cloud services are required for application processing.
 