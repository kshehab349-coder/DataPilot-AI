# DataPilot AI — منصة تحليل البيانات الذكية

مشروع Full-Stack متكامل لتحليل ملفات CSV و Excel واستخراج أفضل النتائج والتوصيات باستخدام:
- **Backend & API:** FastAPI + Pandas + NumPy
- **Frontend:** HTML + Tailwind CSS + JavaScript + Chart.js

## طريقة التشغيل (على Windows)

### 1. تشغيل الـ Backend (الـ API)
- اضغط دبل كليك على ملف `start_backend.bat` (أو افتح CMD جوه مجلد `backend` ونفذ الأوامر):
```cmd
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```
هتلاقي السيرفر شغال على: `http://127.0.0.1:8000`
وتوثيق الـ API التفاعلي على: `http://127.0.0.1:8000/docs`

### 2. تشغيل الـ Frontend
- افتح ملف `frontend/index.html` مباشرة في المتصفح (Chrome أو Edge).
- جرب ترفع ملف التجربة الجاهز `sample_data/sales_sample.csv`.

## هيكل المشروع
```text
ai-data-analyst/
├── backend/
│   ├── main.py            # FastAPI server & /analyze endpoint
│   ├── agent.py           # EDA & Smart Insights Agent
│   ├── requirements.txt   # Python dependencies
│   └── .env.example       # مكان اختياري لـ GEMINI_API_KEY
├── frontend/
│   ├── index.html         # واجهة الداشبورد
│   ├── style.css          # التنسيقات
│   └── script.js          # الربط مع الـ API والرسوم البيانية
├── sample_data/
│   └── sales_sample.csv   # ملف بيانات تجريبي جاهز
├── start_backend.bat      # تشغيل تلقائي للباك اند على Windows
└── README.md              # دليل التشغيل
```
