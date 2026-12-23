import pandas as pd
import numpy as np
from typing import Dict, Any, List


def clean_value(val: Any) -> Any:
    """Convert numpy/pandas types to native JSON-serializable Python types."""
    if pd.isna(val):
        return None
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        if np.isinf(val) or np.isnan(val):
            return 0.0
        return round(float(val), 2)
    return val


def detect_data_quality_issues(df: pd.DataFrame) -> Dict[str, Any]:
    """Detect missing values, duplicates, and constant columns."""
    total_rows = len(df)
    missing_per_col = {col: int(df[col].isnull().sum()) for col in df.columns}
    total_missing = sum(missing_per_col.values())
    duplicate_rows = int(df.duplicated().sum())
    constant_cols = [col for col in df.columns if df[col].nunique(dropna=True) <= 1]

    # Simple quality score out of 100
    cell_count = max(total_rows * max(len(df.columns), 1), 1)
    missing_penalty = (total_missing / cell_count) * 40
    dup_penalty = (duplicate_rows / max(total_rows, 1)) * 30
    const_penalty = (len(constant_cols) / max(len(df.columns), 1)) * 15
    quality_score = max(0, round(100 - missing_penalty - dup_penalty - const_penalty, 1))

    return {
        "quality_score": quality_score,
        "total_missing": total_missing,
        "duplicate_rows": duplicate_rows,
        "constant_columns": constant_cols,
        "missing_per_column": missing_per_col,
    }


def analyze_dataset(df: pd.DataFrame, user_question: str = "") -> Dict[str, Any]:
    """
    Comprehensive Exploratory Data Analysis (EDA) & Smart Insights Agent.
    Returns a clean, JSON-serializable dictionary ready for the Frontend Dashboard.
    """
    num_rows, num_cols = df.shape
    quality = detect_data_quality_issues(df)

    # 1. Column profiling
    columns_info: List[Dict[str, Any]] = []
    for col in df.columns:
        col_dtype = str(df[col].dtype)
        missing_count = int(df[col].isnull().sum())
        unique_count = int(df[col].nunique(dropna=True))
        if pd.api.types.is_numeric_dtype(df[col]):
            kind = "numeric"
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            kind = "datetime"
        else:
            kind = "categorical"

        columns_info.append({
            "name": str(col),
            "type": col_dtype,
            "kind": kind,
            "missing_values": missing_count,
            "missing_pct": round((missing_count / max(num_rows, 1)) * 100, 1),
            "unique_values": unique_count,
        })

    # 2. Numeric summary + outlier detection (IQR method)
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    numeric_summary: Dict[str, Dict[str, Any]] = {}
    outliers_report: List[str] = []

    for col in numeric_cols:
        series = df[col].dropna()
        if series.empty:
            continue
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        outliers_count = int(((series < lower_bound) | (series > upper_bound)).sum())

        numeric_summary[str(col)] = {
            "mean": clean_value(series.mean()),
            "median": clean_value(series.median()),
            "std": clean_value(series.std()) if len(series) > 1 else 0.0,
            "min": clean_value(series.min()),
            "max": clean_value(series.max()),
            "sum": clean_value(series.sum()),
            "outliers": outliers_count,
        }
        if outliers_count > 0:
            outliers_report.append(
                f"العمود '{col}' يحتوي على {outliers_count} قيمة شاذة (Outliers) قد تؤثر على المتوسط الحسابي."
            )

    # 3. Correlation highlights (between numeric columns)
    correlations: List[Dict[str, Any]] = []
    if len(numeric_cols) >= 2:
        corr_matrix = df[numeric_cols].corr(numeric_only=True)
        seen = set()
        for c1 in numeric_cols:
            for c2 in numeric_cols:
                if c1 == c2 or (c2, c1) in seen:
                    continue
                seen.add((c1, c2))
                val = corr_matrix.loc[c1, c2]
                if not pd.isna(val) and abs(val) >= 0.4:
                    correlations.append({
                        "col1": str(c1),
                        "col2": str(c2),
                        "correlation": round(float(val), 2),
                        "strength": "قوية" if abs(val) >= 0.7 else "متوسطة",
                        "direction": "طردية" if val > 0 else "عكسية",
                    })
        correlations.sort(key=lambda x: abs(x["correlation"]), reverse=True)

    # 4. Prepare charts (Bar chart + Distribution/Pie chart)
    categorical_cols = [
        c for c in df.select_dtypes(include=["object", "category"]).columns.tolist()
        if 1 < df[c].nunique(dropna=True) <= 50
    ]
    if not categorical_cols:
        categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

    bar_chart = None
    pie_chart = None
    top_performer_text = None

    if categorical_cols and numeric_cols:
        cat_col = categorical_cols[0]
        num_col = numeric_cols[0]
        grouped = (
            df.dropna(subset=[cat_col])
            .groupby(cat_col)[num_col]
            .sum()
            .sort_values(ascending=False)
            .head(8)
        )
        bar_chart = {
            "title": f"مجموع {num_col} حسب {cat_col} (أعلى {len(grouped)})",
            "label_column": str(cat_col),
            "value_column": str(num_col),
            "labels": [str(x) for x in grouped.index.tolist()],
            "values": [clean_value(v) for v in grouped.values.tolist()],
        }
        if len(grouped) > 0:
            top_name = str(grouped.index[0])
            top_val = clean_value(grouped.values[0])
            total_sum = float(grouped.values.sum()) or 1.0
            share = round((float(grouped.values[0]) / total_sum) * 100, 1)
            top_performer_text = f"أعلى فئة في '{cat_col}' هي '{top_name}' بإجمالي {top_val} ({share}% من أعلى الفئات)."

        # Second chart: count distribution of top categories
        cat_for_pie = categorical_cols[1] if len(categorical_cols) > 1 else categorical_cols[0]
        counts = df[cat_for_pie].value_counts(dropna=True).head(6)
        pie_chart = {
            "title": f"توزيع التكرارات لـ {cat_for_pie}",
            "label_column": str(cat_for_pie),
            "labels": [str(x) for x in counts.index.tolist()],
            "values": [int(v) for v in counts.values.tolist()],
        }
    elif numeric_cols:
        # Fallback if there are no categorical columns: show histogram bins of first numeric column
        num_col = numeric_cols[0]
        counts, bin_edges = np.histogram(df[num_col].dropna(), bins=min(8, max(3, int(np.sqrt(num_rows)))))
        labels = [f"{round(float(bin_edges[i]), 1)} - {round(float(bin_edges[i+1]), 1)}" for i in range(len(counts))]
        bar_chart = {
            "title": f"توزيع القيم في {num_col}",
            "label_column": str(num_col),
            "value_column": "التكرار",
            "labels": labels,
            "values": [int(c) for c in counts],
        }

    # 5. Generate Executive Insights & Actionable Recommendations
    insights: List[str] = [
        f"تم تحليل {num_rows:,} صف و {num_cols} عمود بنجاح بدرجة جودة بيانات {quality['quality_score']}/100."
    ]
    if top_performer_text:
        insights.append(top_performer_text)
    if quality["total_missing"] > 0:
        insights.append(
            f"يوجد {quality['total_missing']} قيمة مفقودة (Missing Values) — يُنصح بتنظيفها أو تعويضها بالمتوسط قبل بناء أي نموذج ML."
        )
    else:
        insights.append("البيانات نظيفة تماماً ولا تحتوي على أي قيم مفقودة (Missing Values).")

    if quality["duplicate_rows"] > 0:
        insights.append(
            f"تم اكتشاف {quality['duplicate_rows']} صف مكرر (Duplicates) — يُنصح بإزالتها لضمان دقة النتائج."
        )

    if correlations:
        top_corr = correlations[0]
        insights.append(
            f"أقوى علاقة إحصائية: علاقة {top_corr['direction']} {top_corr['strength']} بين '{top_corr['col1']}' و '{top_corr['col2']}' (معامل الارتباط = {top_corr['correlation']})."
        )

    insights.extend(outliers_report[:2])

    # Optional answer if user asked a specific question
    agent_answer = None
    if user_question and user_question.strip():
        q = user_question.strip().lower()
        if any(w in q for w in ["أعلى", "اكبر", "أفضل", "افضل", "top", "max", "best", "highest"]):
            if top_performer_text:
                agent_answer = f"إجابة سؤالك: {top_performer_text}"
            elif numeric_summary:
                first_num = list(numeric_summary.keys())[0]
                agent_answer = f"إجابة سؤالك: أعلى قيمة في '{first_num}' هي {numeric_summary[first_num]['max']}."
        elif any(w in q for w in ["متوسط", "معدل", "mean", "average", "avg"]):
            if numeric_summary:
                parts = [f"{k}: {v['mean']}" for k, v in list(numeric_summary.items())[:3]]
                agent_answer = "إجابة سؤالك — المتوسطات الحسابية: " + " | ".join(parts)
        elif any(w in q for w in ["مفقود", "ناقص", "نقص", "جودة", "clean", "missing", "quality"]):
            agent_answer = (
                f"إجابة سؤالك: درجة جودة البيانات {quality['quality_score']}/100. "
                f"يوجد {quality['total_missing']} قيمة مفقودة و {quality['duplicate_rows']} صف مكرر."
            )
        elif any(w in q for w in ["علاقة", "ارتباط", "correlation"]):
            if correlations:
                c = correlations[0]
                agent_answer = f"إجابة سؤالك: أقوى ارتباط هو {c['direction']} ({c['correlation']}) بين '{c['col1']}' و '{c['col2']}'."
            else:
                agent_answer = "إجابة سؤالك: لا توجد علاقات خطية قوية (≥ 0.4) بين الأعمدة الرقمية الحالية."
        else:
            agent_answer = (
                f"بناءً على تحليل البيانات ({num_rows} صف × {num_cols} عمود): "
                + (top_performer_text or insights[0])
                + " (لتفعيل إجابات حرة متقدمة بالذكاء الاصطناعي التوليدي، يمكنك ربط GEMINI_API_KEY في ملف .env)."
            )

    # 6. Sample preview rows (first 10 rows)
    preview_rows = []
    for _, row in df.head(10).iterrows():
        preview_rows.append({str(k): clean_value(v) for k, v in row.items()})

    return {
        "status": "success",
        "overview": {
            "rows": num_rows,
            "columns": num_cols,
            "numeric_columns_count": len(numeric_cols),
            "categorical_columns_count": len(categorical_cols),
            "missing_values_total": quality["total_missing"],
            "duplicate_rows": quality["duplicate_rows"],
            "quality_score": quality["quality_score"],
        },
        "columns_info": columns_info,
        "numeric_summary": numeric_summary,
        "correlations": correlations,
        "charts": {
            "bar": bar_chart,
            "pie": pie_chart,
        },
        "insights": insights,
        "agent_answer": agent_answer,
        "preview": {
            "columns": [str(c) for c in df.columns.tolist()],
            "rows": preview_rows,
        },
    }
