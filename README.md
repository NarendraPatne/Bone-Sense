# Bone Sense — Bone Tumor Detection & Reporting

Overview
--------
Bone Sense is a hybrid system for bone tumor detection and reporting. It combines:
- A TensorFlow SavedModel multitask vision model (classification, pathology, segmentation)
- A PyTorch X‑ray validator (pre-check)
- A local LLaMA 3 + LoRA adapter for generating medical reports
- PDF report generation using ReportLab

This repository contains the frontend (React) and backend (Flask + models).

Quickstart
----------
1. Clone the repo and create a Python virtual environment:
```powershell
cd "D:\Bone Cancer\Bone Sense Mod"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install backend dependencies:
```powershell
cd backend
pip install -r requirements.txt
```

3. Start the backend (development):
```powershell
# from backend/
python app.py
# or
flask run
```

4. Start the frontend (if applicable):
```bash
# from frontend/
npm install
npm run dev
```

Important Files & Folders
-------------------------
- backend/app.py — Flask application and API endpoints
- backend/models/multitask_handler.py — TF SavedModel inference, preprocessing, gradcam & segmentation overlays
- backend/models/xray_checker.py — PyTorch model to validate X‑ray inputs
- backend/models/llama_report_handler.py — LLM report generation (LLaMA + LoRA)
- backend/models/savedmodel/ — TensorFlow SavedModel directory (DO NOT commit large model files)
- static/heatmaps & static/reports — generated images and PDF reports
- frontend/src — React frontend components

Model files and .gitignore
--------------------------
Do NOT commit large model files to the repo. The provided `.gitignore` already excludes:
- node_modules/
- Python venvs (.venv, venv, etc.)
- backend/models/ (large model directories)

If you accidentally committed large files, use BFG or `git filter-repo` to remove them from history before pushing.

API Endpoints (summary)
-----------------------
- `GET /health` — server and model status
- `POST /analyze_json` — X‑ray gate (returns whether file is an X‑ray)
- `POST /predict` — run full vision pipeline (returns JSON with fields below)
- `POST /report` — generate LLM report (may be slow; consider async invocation)
- `POST /generate_pdf` — produce PDF with images + LLM text

Output (predict)
----------------
The `/predict` response preserves this structure:
- `multiclass_label`
- `multiclass_confidence`
- `predictions`
- `pathologies`
- `pathology_scores`
- `tumor_subtype`
- `tumor_subtype_confidence`
- `segmentation_url` (data URL)
- `gradcam_url` (data URL)
- `segmentation_filename`
- `gradcam_filename`

Troubleshooting
---------------
- Uniform/class confusion (e.g., all outputs "normal"):
  - Check `backend/models/multiclass_labels.json` matches the model's softmax classes (order & count).
  - Verify preprocessing is identical to training: resize 384×384 and normalize `(image / 127.5) - 1.0`.
  - Inspect SavedModel outputs with the diagnostic script (see backend logs for serving signature names and shapes).
- If generating reports blocks the frontend, run report generation asynchronously (background thread / job queue) and poll a status endpoint.
- If push to GitHub fails due to large files, identify tracked large files:
```powershell
# show tracked large files
git ls-files | ForEach-Object { if (Test-Path $_) { [PSCustomObject]@{ Path = $_; Size = (Get-Item $_).Length } } } |
  Sort-Object Size -Descending | Select-Object -First 20
# list LFS objects
git lfs ls-files
```

Git push notes
--------------
- Make sure `.gitignore` excludes `backend/models/` and venvs before adding & committing.
- To remove already-tracked large files from the index (keeps local copies):
```powershell
git rm -r --cached backend/models
git rm -r --cached .venv venv
git add .gitignore
git commit -m "Remove large model files and virtualenv from index"
git push origin main
```
- If history contains big objects, use BFG or `git filter-repo` to purge them, then `git push --force`.

Security & Privacy
------------------
- Do not store PHI in the repo.
- Store credentials and secrets in environment variables, not checked-in files.

License & Contact
-----------------
Add your preferred license file (e.g., MIT) and maintainer contact info.

---

For specific changes (e.g., async report endpoint, SavedModel debugging scripts, or CI setup), request the exact small change and I'll provide the file edits/commands.
