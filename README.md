# SmartHealth AI

*Your Symptoms, Our Smart Guidance!*

A health information website in English, Hindi and Marathi. It helps people understand symptoms, care for themselves safely, and know when to see a doctor. **It does not diagnose illness or prescribe medicine.**

## Start the website

You need Python 3.10+, Node.js 20+ and MongoDB running on this computer.

1. Double-click `start.bat`. The first run installs everything.
2. Open <http://localhost:5000>.

Create an administrator (run in this folder, then log in on the website and open **Admin panel**):

```powershell
backend\.venv\Scripts\python backend\run.py create-admin
```

On Linux or in a cloud workspace, with MongoDB running:

```bash
(cd frontend && npm install && npm run build)
python3 -m venv backend/.venv && backend/.venv/bin/pip install -r backend/requirements.txt
backend/.venv/bin/python backend/run.py
```

The class presentation is `SmartHealth-AI-Presentation.pptx`.

If you change anything in `frontend/src`, rebuild with `npm run build` inside `frontend`. For live editing, keep `start.bat` running and use `npm run dev`, then open <http://localhost:5173>.

## How it works

| Part | Technology |
| --- | --- |
| Website | React, Vite, Tailwind CSS, Leaflet maps |
| Server | Python Flask, REST API under `/api` |
| Database | MongoDB (`smarthealth_ai`) |
| Language understanding | scikit-learn TF-IDF |
| Login | JWT in an HttpOnly cookie, scrypt password hashing |

**Symptom checker** (`backend/app/engine/assess.py`)

1. Emergency warning signs are checked first. If one is present, the routine assessment never runs.
2. Typed or spoken words are matched to known symptoms, allowing for spelling mistakes and "no fever".
3. Written rules in `backend/app/data/conditions.py` decide which possible causes fit. Each links to a WHO or NHS page.
4. Severity, temperature, duration, age and health conditions decide how soon to see a doctor.

**Why AI does not predict diseases here.** A trained disease predictor needs clinically tested data, which this project does not have. Machine learning is used only to understand words and to find the closest prepared answer in the chatbot. No percentages are shown, because there is no tested way to calculate them.

## Safety and privacy

- Emergency signs and matching rules are code. The admin panel cannot change them, and it rejects text that contains doses.
- Admins cannot see age, health conditions or assessments.
- Guests' answers, chat messages and uploaded reports are never stored.
- People can download or permanently delete their data from their profile.

## Known limits

- **No doctor has reviewed the content yet.** It was written from WHO, NHS and MedlinePlus guidance. Ask a doctor to check it, and a fluent speaker to check the Hindi and Marathi, before real patients use it. Record the reviewer in the admin panel.
- Emergency numbers are for India.
- Medicine reminders ring only while the website is open.
- The report explainer reads PDFs with real text, text files and typed values. It cannot read photos or scans.
- Voice input needs Chrome or Edge, a microphone and usually the internet.
- The hospital map uses free OpenStreetMap services and needs the internet.
- Health records are protected by login but are not separately encrypted inside MongoDB. Before putting this online, use HTTPS (`COOKIE_SECURE=1`), a MongoDB password and disk encryption.

## Tests

MongoDB must be running. Tests use a temporary database and delete it afterwards.

```powershell
cd backend; .venv\Scripts\python -m pytest
```
