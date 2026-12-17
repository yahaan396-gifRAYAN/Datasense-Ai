import io, os, re, time, uuid, pickle
from pathlib import Path
import numpy as np, pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

is_text = lambda s: s.dtype == object or pd.api.types.is_string_dtype(s)
app = FastAPI(title="DataSense AI")
@app.middleware("http")
async def catch_errors(request, call_next):
    try: return await call_next(request)
    except Exception as e:
        import traceback; traceback.print_exc()
        return JSONResponse({"detail": f"Server error ({type(e).__name__}): {e}"}, status_code=500)

app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "*").split(","), allow_methods=["*"], allow_headers=["*"])
DATA = Path(os.getenv("DATA_DIR", "data")); DATA.mkdir(exist_ok=True)
MAX = 50 * 1024 * 1024
TTL = 24 * 3600
ID_RE = re.compile(r"^[0-9a-f]{32}$")
IDLIKE = re.compile(r"(^id$|_id$|^id_|index|zip|postal|phone|code|year$)", re.I)

def cleanup():
    for p in DATA.glob("*.pkl"):
        if time.time() - p.stat().st_mtime > TTL: p.unlink(missing_ok=True)

def save(fid, s): 
    with open(DATA / f"{fid}.pkl", "wb") as f: pickle.dump(s, f)

def get(fid):
    p = DATA / f"{fid}.pkl"
    if not ID_RE.match(fid) or not p.exists(): raise HTTPException(404, "File not found or expired. Please upload again.")
    with open(p, "rb") as f: return pickle.load(f)

def read_csv(raw):
    for enc in ("utf-8-sig", "latin-1"):
        try: return pd.read_csv(io.BytesIO(raw), encoding=enc, sep=None, engine="python")
        except UnicodeDecodeError: continue
        except pd.errors.EmptyDataError: raise HTTPException(400, "The file is empty.")
        except pd.errors.ParserError: raise HTTPException(400, "The CSV file is malformed.")
    raise HTTPException(400, "Unsupported file encoding.")

def prep(df):
    df = df.copy(); df.columns = [str(c).strip() or f"Column {i+1}" for i, c in enumerate(df.columns)]
    df = df.loc[:, ~pd.Index(df.columns).duplicated()].replace([np.inf, -np.inf], np.nan)
    df = df.dropna(how="all").dropna(axis=1, how="all")
    if df.empty: raise HTTPException(400, "The file contains no data.")
    for c in df.columns:
        if is_text(df[c]):
            s = df[c].astype(str).str.strip().replace({"nan": np.nan, "None": np.nan, "": np.nan})
            t = s
            for ch in (",", "$", "\u20b9", "\u20ac", "\u00a3"): t = t.str.replace(ch, "", regex=False)
            num = pd.to_numeric(t, errors="coerce")
            nn = s.notna().sum()
            if nn and num.notna().sum() / nn > .9: df[c] = num
            else:
                d = pd.to_datetime(s, errors="coerce") if any(k in c.lower() for k in ("date", "time", "day", "month")) else None
                df[c] = d if d is not None and nn and d.notna().sum() / nn > .8 else s
    return df.reset_index(drop=True)

def js(v):
    if isinstance(v, pd.Timestamp): return None if pd.isna(v) else v.strftime("%Y-%m-%d")
    if v is None or (not isinstance(v, (str, bytes)) and pd.isna(v)): return None
    return v.item() if isinstance(v, np.generic) else v

fl = lambda x: 0.0 if pd.isna(x) or np.isinf(x) else float(x)

@app.get("/health")
def health(): return {"status": "ok"}

@app.post("/upload")
async def upload(file: UploadFile = File(...), sheet: str | None = None):
    name = (file.filename or "").lower()
    if not name.endswith((".csv", ".xlsx", ".xls")): raise HTTPException(400, "Only .csv, .xlsx and .xls files are supported.")
    raw = bytearray()
    while chunk := await file.read(1024 * 1024):
        raw += chunk
        if len(raw) > MAX: raise HTTPException(413, "File exceeds the 50MB limit.")
    if not raw: raise HTTPException(400, "The file is empty.")
    sheets = []
    try:
        if name.endswith(".csv"): df = read_csv(bytes(raw))
        else:
            xl = pd.ExcelFile(io.BytesIO(bytes(raw))); sheets = xl.sheet_names
            df = xl.parse(sheet if sheet in sheets else sheets[0])
    except HTTPException: raise
    except Exception: raise HTTPException(400, "The file could not be read. Please check that it is a valid spreadsheet.")
    df = prep(df); cleanup(); fid = uuid.uuid4().hex
    save(fid, {"df": df, "name": file.filename, "cleaned": False, "report": {"duplicates": 0, "missing": 0}})
    return {"file_id": fid, "filename": file.filename, "sheets": sheets, "rows": len(df), "columns": len(df.columns)}

@app.get("/preview/{fid}")
def preview(fid: str):
    df = get(fid)["df"].head(10)
    return {"columns": list(df.columns), "rows": [[js(v) for v in r] for r in df.itertuples(index=False)]}

@app.post("/clean/{fid}")
def clean(fid: str):
    s = get(fid); df = s["df"]
    if s["cleaned"]: return s["report"]
    before = len(df); df = df.drop_duplicates(); dups = before - len(df); missing = int(df.isna().sum().sum())
    for c in df.columns:
        if df[c].isna().any():
            if pd.api.types.is_numeric_dtype(df[c]): df[c] = df[c].fillna(df[c].median())
            elif pd.api.types.is_datetime64_any_dtype(df[c]): df[c] = df[c].ffill().bfill()
            else:
                m = df[c].mode(); df[c] = df[c].fillna(m.iloc[0] if len(m) else "Unknown")
    s.update(df=df.reset_index(drop=True), cleaned=True, report={"duplicates": dups, "missing": missing}); save(fid, s)
    return s["report"]

def analyze_df(df, start=None, end=None, cat_col=None, cat_val=None, val_col=None, date_col=None):
    cols = list(df.columns)
    dates = [c for c in cols if pd.api.types.is_datetime64_any_dtype(df[c])]
    nums = [c for c in cols if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])]
    cats = [c for c in cols if is_text(df[c]) and 1 < df[c].nunique() <= max(50, len(df) * .2)]
    good = [c for c in nums if not IDLIKE.search(c)] or nums
    date_c = date_col if date_col in dates else (dates[0] if dates else None)
    cat_c = cat_col if cat_col in cats else (cats[0] if cats else None)
    val = val_col if val_col in nums else next((c for c in good if re.search("revenue|sales|amount|total|price|profit", c, re.I)), good[0] if good else None)
    filt = {"date_col": date_c, "category_col": cat_c, "value_col": val, "date_cols": dates, "category_cols": cats, "numeric_cols": nums,
            "categories": sorted(map(str, df[cat_c].dropna().unique()))[:200] if cat_c else [],
            "min_date": js(df[date_c].min()) if date_c else None, "max_date": js(df[date_c].max()) if date_c else None}
    if date_c and start: df = df[df[date_c] >= pd.to_datetime(start, errors="coerce")]
    if date_c and end: df = df[df[date_c] < pd.to_datetime(end, errors="coerce") + pd.Timedelta(days=1)]
    if cat_c and cat_val: df = df[df[cat_c].astype(str) == cat_val]
    n = len(df); ch = {"bar": [], "line": [], "pie": [], "hist": []}; ins = []
    k = {"rows": n, "columns": len(cols), "total": fl(df[val].sum()) if val and n else 0.0, "average": fl(df[val].mean()) if val and n else 0.0, "value_col": val}
    if not n: ins.append("No records match the selected filters.")
    if val and cat_c and n:
        g = df.groupby(cat_c)[val].sum().sort_values(ascending=False); gp = g[g > 0]
        ch["bar"] = [{"name": str(i), "value": round(fl(v), 2)} for i, v in g.head(10).items()]
        ch["pie"] = [{"name": str(i), "value": round(fl(v), 2)} for i, v in gp.head(6).items()]
        if gp.sum() > 0: ins.append(f"{gp.index[0]} was the top-performing {cat_c.lower()}, contributing {gp.iloc[0] / gp.sum() * 100:.1f}% of total {val.lower()}.")
    if val and date_c and n:
        d = df.dropna(subset=[date_c]); long = (d[date_c].max() - d[date_c].min()).days > 62
        t = d.set_index(date_c)[val].resample("MS" if long else "D").sum()
        fmt = "%b %Y" if long else "%d %b"
        ch["line"] = [{"name": i.strftime(fmt), "value": round(fl(v), 2)} for i, v in t.items()]
        if len(t) >= 2 and t.iloc[-2] != 0:
            p = (t.iloc[-1] - t.iloc[-2]) / abs(t.iloc[-2]) * 100
            ins.append(f"{val} {'increased' if p >= 0 else 'decreased'} by {abs(p):.1f}% in {ch['line'][-1]['name']} compared to {ch['line'][-2]['name']}.")
        if len(t) >= 3:
            ins.append(f"A consistent upward trend was observed from {ch['line'][0]['name']} to {ch['line'][-1]['name']}." if (t.diff().dropna() > 0).mean() >= .7
                       else f"{val} fluctuated across the period, peaking in {t.idxmax().strftime(fmt)}.")
    if val and n and df[val].notna().any():
        cnt, e = np.histogram(df[val].dropna(), bins=10)
        ch["hist"] = [{"name": f"{e[i]:,.0f}-{e[i+1]:,.0f}", "value": int(cnt[i])} for i in range(len(cnt))]
        ins.append(f"The average {val.lower()} is {k['average']:,.2f}, ranging from {fl(df[val].min()):,.2f} to {fl(df[val].max()):,.2f}.")
    return {"kpis": k, "charts": ch, "insights": ins, "filters": filt,
            "table": {"columns": cols, "rows": [[js(v) for v in r] for r in df.head(500).itertuples(index=False)]}}

def run(fid, start, end, category_col, category, value_col, date_col):
    return analyze_df(get(fid)["df"], start, end, category_col, category, value_col, date_col)

@app.get("/analyze/{fid}")
def analyze(fid: str, start: str | None = None, end: str | None = None, category_col: str | None = None, category: str | None = None, value_col: str | None = None, date_col: str | None = None):
    return run(fid, start, end, category_col, category, value_col, date_col)

@app.get("/download-pdf/{fid}")
def pdf(fid: str, start: str | None = None, end: str | None = None, category_col: str | None = None, category: str | None = None, value_col: str | None = None, date_col: str | None = None):
    s = get(fid); a = run(fid, start, end, category_col, category, value_col, date_col); st = getSampleStyleSheet(); k = a["kpis"]
    tbl = lambda rows: (lambda t: (t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.black), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), .3, colors.grey)])), t)[1])(Table(rows))
    el = [Paragraph("DataSense AI - Analytics Report", st["Title"]), Paragraph(f"Source file: {s['name']}", st["Normal"]), Spacer(1, 12),
          tbl([["Total Rows", "Total Columns", f"Total {k['value_col']}", "Average"], [f"{k['rows']:,}", k["columns"], f"{k['total']:,.2f}", f"{k['average']:,.2f}"]]), Spacer(1, 12),
          Paragraph(f"Cleaning summary: {s['report']['duplicates']} duplicates removed, {s['report']['missing']} missing values fixed.", st["Normal"]), Spacer(1, 12), Paragraph("Key Insights", st["Heading2"])]
    el += [Paragraph("&bull; " + i, st["Normal"]) for i in a["insights"]] or [Paragraph("No insights available.", st["Normal"])]
    b = a["charts"]["bar"]
    if b:
        d = Drawing(450, 200); c = VerticalBarChart(); c.x, c.y, c.width, c.height = 30, 40, 400, 140
        c.data = [[x["value"] for x in b]]; c.categoryAxis.categoryNames = [x["name"][:10] for x in b]; c.categoryAxis.labels.fontSize = 6
        c.bars[0].fillColor = colors.black; d.add(c)
        el += [Spacer(1, 12), Paragraph("Top Categories", st["Heading2"]), d]
    buf = io.BytesIO(); SimpleDocTemplate(buf, pagesize=A4).build(el); buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=datasense-report.pdf"})

@app.get("/download-excel/{fid}")
def excel(fid: str, start: str | None = None, end: str | None = None, category_col: str | None = None, category: str | None = None, value_col: str | None = None, date_col: str | None = None):
    s = get(fid); a = run(fid, start, end, category_col, category, value_col, date_col); k = a["kpis"]; buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.DataFrame([["Total Rows", k["rows"]], ["Total Columns", k["columns"]], [f"Total {k['value_col']}", k["total"]], ["Average", k["average"]]] + [["Insight", i] for i in a["insights"]], columns=["Metric", "Value"]).to_excel(w, sheet_name="Summary", index=False)
        s["df"].to_excel(w, sheet_name="Cleaned Data", index=False)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=datasense-report.xlsx"})

STATIC = Path(os.getenv("STATIC_DIR") or Path(__file__).resolve().parent.parent / "frontend" / "dist")
if (STATIC / "index.html").exists():
    app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")