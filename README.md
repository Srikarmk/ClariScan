# AI Voice Radiology Report Summarizer

A healthcare-focused AI tool that summarizes radiology reports using Google Cloud Gemini, converts the summary into natural speech using ElevenLabs, and provides full observability using Datadog. Built for the AI Partner Catalyst Hackathon.

## 🚀 Features

- **Paste or upload a radiology report**
- **Gemini extracts:**
  - Key findings
  - Impression
  - Urgency level (Low / Moderate / Critical)
  - Plain‑language summary
- **ElevenLabs generates a spoken audio summary**
- **Datadog tracks:**
  - LLM latency
  - TTS latency
  - Error rates
  - Critical-case alerts
- **Cloud Run deployment-ready**

## 🏗️ Architecture

```
Frontend (Streamlit) → Sends report text
Backend (FastAPI) → Calls Gemini + ElevenLabs + Datadog
Datadog Dashboard → Observability & Alerts
Cloud Run → Deployment
```

## 📦 Project Structure

```
radiology-ai/
├── backend/
│   ├── main.py
│   ├── gemini.py
│   ├── elevenlabs_tts.py
│   ├── datadog_logger.py
│   ├── models.py
│   ├── Dockerfile
│   ├── .env
├── frontend/
│   ├── app.py
├── requirements.txt
└── README.md
```

## 🔧 Environment Variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_key
ELEVENLABS_API_KEY=your_key
DATADOG_API_KEY=your_key
DATADOG_APP_KEY=your_key
```

## ▶️ Running Locally

### Install dependencies
```bash
pip install -r requirements.txt
```

### Run backend
```bash
cd backend
uvicorn main:app --reload --port 8000
```

### Run frontend
```bash
cd frontend
streamlit run app.py
```

## 🐳 Docker Build & Run

```bash
docker build -t radiology-backend .
docker run -p 8000:8000 --env-file .env radiology-backend
```

## ☁️ Deploy to Cloud Run

```bash
gcloud builds submit --tag gcr.io/<PROJECT_ID>/radiology-backend

gcloud run deploy radiology-backend \
  --image gcr.io/<PROJECT_ID>/radiology-backend \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY=xxx,ELEVENLABS_API_KEY=xxx,DATADOG_API_KEY=xxx,DATADOG_APP_KEY=xxx
```

## 📊 Datadog Setup

### Dashboard Widgets
- Gemini latency
- ElevenLabs latency
- Critical-case count
- Error logs

### Detection Rule
Trigger alert when: `critical_cases > 0` in last 5 minutes

## 🧪 Sample Radiology Reports

### ✅ Chest X-Ray — Normal
```
The lungs are clear. No focal consolidation, pleural effusion, or pneumothorax. 
Cardiomediastinal silhouette is normal. No acute osseous abnormality.

Impression: No acute cardiopulmonary process.
```

### ✅ CT Brain — Critical Finding
```
There is a 2.5 cm acute intraparenchymal hemorrhage in the left temporal lobe 
with surrounding vasogenic edema. Mild midline shift of 3 mm is noted.

Impression: Acute intracranial hemorrhage with mass effect. Critical finding.
```

## 👥 Authors

- **Kameswara Sai Srikar Manda** - Graduate Student – Data Science @ Northeastern
- **Agnel Salve** - Graduate Student – Information Systems @ Northeastern

---

**Built for AI Partner Catalyst Hackathon**

