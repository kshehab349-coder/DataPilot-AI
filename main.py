from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import io
from typing import Optional
from agent import analyze_dataset

app = FastAPI(
    title="DataPilot AI — Data Analyst API",
    description="API متكامل لتحليل ملفات CSV و Excel واستخراج أفضل النتائج والتوصيات.",
    version="1.0.0",
)

# تفعيل CORS عشان الـ Frontend يقدر يكلم الـ Backend من أي بورت
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "DataPilot AI API",
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/analyze")
async def analyze_file(
    file: UploadFile = File(...),
    question: Optional[str] = Form(default=""),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="لم يتم اختيار أي ملف.")

    filename = file.filename.lower()
    if not (filename.endswith(".csv") or filename.endswith(".xlsx") or filename.endswith(".xls")):
        raise HTTPException(
            status_code=400,
            detail="صيغة الملف غير مدعومة. يرجى رفع ملف CSV أو Excel (.xlsx / .xls).",
        )

    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="الملف المرفوع فارغ.")

        if filename.endswith(".csv"):
            # Try utf-8 first, fallback to latin-1 for older Arabic/Windows CSVs
            try:
                df = pd.read_csv(io.BytesIO(contents), encoding="utf-8-sig")
            except UnicodeDecodeError:
                df = pd.read_csv(io.BytesIO(contents), encoding="cp1256")
        else:
            df = pd.read_excel(io.BytesIO(contents))

        if df.empty or len(df.columns) == 0:
            raise HTTPException(status_code=400, detail="الملف لا يحتوي على بيانات صالحة للتحليل.")

        result = analyze_dataset(df, user_question=question or "")
        result["filename"] = file.filename
        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"حدث خطأ أثناء تحليل الملف: {str(e)}")
