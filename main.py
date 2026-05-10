from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Optional
import uuid, os

app = FastAPI()

class PCSEntry(BaseModel):
    year: int
    pcs: float
    dept_avg: float
    top25: float
    classification: str
    trend: str

class EngagementEntry(BaseModel):
    year: int
    engagement: float
    dept_avg: float
    training_h: float
    potential: str
    score_360: Optional[float] = None

class AbsenceEntry(BaseModel):
    year: int
    sick_days: int
    episodes: int
    dept_avg: float
    status: str

class BonusEntry(BaseModel):
    year: int
    bonus_pct: float
    dept_avg: float
    trend: str

class Strength(BaseModel):
    title: str
    evidence: str

class Development(BaseModel):
    title: str
    suggestion: str

class ConversationTopic(BaseModel):
    title: str
    intro: str
    question: str
    followup: str
    future: str

class ReportData(BaseModel):
    employee_name: str
    employee_id: str
    department: str
    position: str
    level: str
    fte: float
    hire_date: str
    status: str
    pcs_data: List[PCSEntry]
    engagement_data: List[EngagementEntry]
    absence_data: List[AbsenceEntry]
    bonus_data: List[BonusEntry]
    flight_risk: str
    flight_risk_reason: str
    flight_risk_context: str
    flight_risk_action: str
    strengths: List[Strength]
    development: List[Development]
    conversation_topics: List[ConversationTopic]
    pcs_interpretation: Optional[str] = ""
    engagement_interpretation: Optional[str] = ""
    absence_interpretation: Optional[str] = ""
    bonus_interpretation: Optional[str] = ""
    data_notes: str

@app.get("/")
def root():
    return {"status": "NorFood Charts API running"}

@app.post("/generate-report")
async def generate_report(data: ReportData):
    html = build_html(data)
    filename = "report_" + uuid.uuid4().hex[:8] + ".html"
    filepath = "/tmp/" + filename
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)
    return {
        "download_url": "/download/" + filename,
        "message": "Report ready. Open the link and use Ctrl+P to save as PDF."
    }

@app.get("/download/{filename}")
async def download(filename: str):
    filepath = "/tmp/" + filename
    if not os.path.exists(filepath):
        return JSONResponse(status_code=404, content={"error": "File not found"})
    return FileResponse(filepath, media_type="text/html", filename=filename)

def td(val):
    return "<td style='padding:9px 12px;border-bottom:1px solid #ede9e3'>" + str(val) + "</td>"

def th(val):
    return "<th style='background:#01696f;color:white;padding:10px 12px;text-align:left'>" + str(val) + "</th>"

def wrap_section(title, content):
    return (
        "<div style='background:white;border-radius:12px;padding:22px;margin-bottom:22px'>"
        "<div style='font-size:15px;font-weight:700;color:#01696f;margin-bottom:14px;"
        "border-bottom:2px solid #f0ede8;padding-bottom:8px'>" + title + "</div>"
        + content + "</div>"
    )

def build_table(headers, rows):
    head = "<tr>" + "".join(th(h) for h in headers) + "</tr>"
    body = "".join("<tr>" + "".join(td(c) for c in row) + "</tr>" for row in rows)
    return "<table style='width:100%;border-collapse:collapse;font-size:13px'><thead>" + head + "</thead><tbody>" + body + "</tbody></table>"

def signed(val, decimals=2):
    return ("{:+." + str(decimals) + "f}").format(val)

def interpretation_box(text):
    if not text:
        return ""
    return (
        "<div style='background:#f0f7f7;border-left:4px solid #01696f;padding:12px 16px;"
        "border-radius:6px;margin-top:14px;font-size:13px;color:#1a3a3a'>"
        "<b>Interpretation:</b> " + text + "</div>"
    )

def svg_line_chart(entries, value_fn, label, color, dept_fn=None, top_fn=None):
    W, H = 560, 170
    pl, pr, pt, pb = 44, 20, 20, 30
    years = [e.year for e in entries]
    vals = [value_fn(e) for e in entries]
    depts = [dept_fn(e) for e in entries] if dept_fn else []
    tops = [top_fn(e) for e in entries] if top_fn else []
    all_v = vals + depts + tops
    mn, mx = min(all_v) - 0.2, max(all_v) + 0.2

    def px(i):
        return pl + i * (W - pl - pr) / max(len(years) - 1, 1)
    def py(v):
        return pt + (H - pt - pb) * (1 - (v - mn) / (mx - mn))

    out = "<svg width='100%' viewBox='0 0 " + str(W) + " " + str(H) + "' xmlns='http://www.w3.org/2000/svg' style='margin-top:12px;display:block'>"

    # grid lines
    for i in range(4):
        gy = round(pt + i * (H - pt - pb) / 3, 1)
        out += "<line x1='" + str(pl) + "' y1='" + str(gy) + "' x2='" + str(W - pr) + "' y2='" + str(gy) + "' stroke='#e8e4df' stroke-width='1'/>"

    # dept avg line
    if dept_fn and len(depts) > 1:
        pts = " ".join(str(round(px(i), 1)) + "," + str(round(py(depts[i]), 1)) for i in range(len(years)))
        out += "<polyline points='" + pts + "' fill='none' stroke='#bbb' stroke-width='1.5' stroke-dasharray='5,3'/>"
    # top25 line
    if top_fn and len(tops) > 1:
        pts = " ".join(str(round(px(i), 1)) + "," + str(round(py(tops[i]), 1)) for i in range(len(years)))
        out += "<polyline points='" + pts + "' fill='none' stroke='#d19900' stroke-width='1.5' stroke-dasharray='3,3'/>"
    # main line
    if len(vals) > 1:
        pts = " ".join(str(round(px(i), 1)) + "," + str(round(py(vals[i]), 1)) for i in range(len(years)))
        out += "<polyline points='" + pts + "' fill='none' stroke='" + color + "' stroke-width='2.5'/>"

    # dots + labels
    for i in range(len(years)):
        cx, cy = round(px(i), 1), round(py(vals[i]), 1)
        out += "<circle cx='" + str(cx) + "' cy='" + str(cy) + "' r='4' fill='" + color + "'/>"
        out += "<text x='" + str(cx) + "' y='" + str(cy - 7) + "' text-anchor='middle' font-size='10' fill='" + color + "'>" + str(round(vals[i], 1)) + "</text>"
        out += "<text x='" + str(cx) + "' y='" + str(H - 8) + "' text-anchor='middle' font-size='10' fill='#888'>" + str(years[i]) + "</text>"

    # legend
    lx = pl
    out += "<circle cx='" + str(lx + 5) + "' cy='10' r='4' fill='" + color + "'/><text x='" + str(lx + 12) + "' y='14' font-size='10' fill='" + color + "'>" + label + "</text>"
    if dept_fn:
        out += "<line x1='" + str(lx + 100) + "' y1='10' x2='" + str(lx + 116) + "' y2='10' stroke='#bbb' stroke-width='2' stroke-dasharray='4,2'/><text x='" + str(lx + 120) + "' y='14' font-size='10' fill='#888'>Dept. Avg</text>"
    if top_fn:
        out += "<line x1='" + str(lx + 210) + "' y1='10' x2='" + str(lx + 226) + "' y2='10' stroke='#d19900' stroke-width='2' stroke-dasharray='3,2'/><text x='" + str(lx + 230) + "' y='14' font-size='10' fill='#d19900'>Top 25%</text>"

    out += "</svg>"
    return out

def svg_bar_chart(entries, value_fn, dept_fn, label, color):
    W, H = 560, 170
    pl, pr, pt, pb = 44, 20, 20, 30
    n = len(entries)
    gw = (W - pl - pr) / max(n, 1)
    bw = gw * 0.3
    vals = [value_fn(e) for e in entries]
    depts = [dept_fn(e) for e in entries]
    mx = max(vals + depts) * 1.2

    def bh(v):
        return (H - pt - pb) * v / mx
    def by(v):
        return H - pb - bh(v)
    def bx1(i):
        return pl + i * gw + gw * 0.12
    def bx2(i):
        return bx1(i) + bw + 4

    out = "<svg width='100%' viewBox='0 0 " + str(W) + " " + str(H) + "' xmlns='http://www.w3.org/2000/svg' style='margin-top:12px;display:block'>"

    # grid
    for i in range(4):
        gy = round(pt + i * (H - pt - pb) / 3, 1)
        out += "<line x1='" + str(pl) + "' y1='" + str(gy) + "' x2='" + str(W - pr) + "' y2='" + str(gy) + "' stroke='#e8e4df' stroke-width='1'/>"

    for i, e in enumerate(entries):
        v, d = vals[i], depts[i]
        x1, x2 = round(bx1(i), 1), round(bx2(i), 1)
        bh1, bh2 = round(bh(v), 1), round(bh(d), 1)
        by1, by2 = round(by(v), 1), round(by(d), 1)
        out += "<rect x='" + str(x1) + "' y='" + str(by1) + "' width='" + str(round(bw, 1)) + "' height='" + str(bh1) + "' fill='" + color + "' rx='2'/>"
        out += "<rect x='" + str(x2) + "' y='" + str(by2) + "' width='" + str(round(bw, 1)) + "' height='" + str(bh2) + "' fill='#bbb' rx='2'/>"
        out += "<text x='" + str(round(x1 + bw / 2, 1)) + "' y='" + str(by1 - 3) + "' text-anchor='middle' font-size='9' fill='" + color + "'>" + str(round(v, 1)) + "</text>"
        lbl_x = round(bx1(i) + bw + 2, 1)
        out += "<text x='" + str(lbl_x) + "' y='" + str(H - 8) + "' text-anchor='middle' font-size='10' fill='#888'>" + str(e.year) + "</text>"

    # legend
    lx = pl
    out += "<rect x='" + str(lx) + "' y='5' width='10' height='10' fill='" + color + "' rx='1'/><text x='" + str(lx + 13) + "' y='14' font-size='10' fill='" + color + "'>" + label + "</text>"
    out += "<rect x='" + str(lx + 120) + "' y='5' width='10' height='10' fill='#bbb' rx='1'/><text x='" + str(lx + 133) + "' y='14' font-size='10' fill='#888'>Dept. Avg</text>"

    out += "</svg>"
    return out

def build_html(d):
    risk_colors = {"LOW": "#437a22", "MEDIUM": "#d19900", "HIGH": "#a12c4a"}
    rc = risk_colors.get(d.flight_risk.upper(), "#004a4e")

    pcs_rows = [
        [r.year, round(r.pcs, 2), round(r.dept_avg, 2), round(r.top25, 2),
         signed(r.pcs - r.dept_avg), r.classification, r.trend]
        for r in d.pcs_data
    ]
    eng_rows = [
        [r.year, round(r.engagement, 1), round(r.dept_avg, 1),
         signed(r.engagement - r.dept_avg, 1), str(int(r.training_h)) + "h", r.potential]
        for r in d.engagement_data
    ]
    abs_rows = [
        [r.year, r.sick_days, r.episodes, round(r.dept_avg, 1), r.status]
        for r in d.absence_data
    ]
    bon_rows = [
        [r.year, str(round(r.bonus_pct, 1)) + "%", str(round(r.dept_avg, 1)) + "%",
         signed(r.bonus_pct - r.dept_avg, 1) + "%", r.trend]
        for r in d.bonus_data
    ]

    pcs_chart = svg_line_chart(d.pcs_data, lambda r: r.pcs, "PCS", "#01696f",
                               dept_fn=lambda r: r.dept_avg, top_fn=lambda r: r.top25)
    eng_chart = svg_line_chart(d.engagement_data, lambda r: r.engagement, "Engagement", "#437a22",
                               dept_fn=lambda r: r.dept_avg)
    abs_chart = svg_bar_chart(d.absence_data, lambda r: float(r.sick_days),
                              lambda r: r.dept_avg, "Sick Days", "#a12c4a")
    bon_chart = svg_bar_chart(d.bonus_data, lambda r: r.bonus_pct,
                              lambda r: r.dept_avg, "Bonus %", "#d19900")

    strengths_html = "".join(
        "<div style='background:#e6f4ea;border-left:4px solid #437a22;padding:14px;"
        "border-radius:8px;margin-bottom:10px'>"
        "<b>&#10003; " + s.title + "</b>"
        "<p style='font-size:13px;margin-top:6px;color:#444'>" + s.evidence + "</p></div>"
        for s in d.strengths
    )
    dev_html = "".join(
        "<div style='background:#fdf8e1;border-left:4px solid #d19900;padding:14px;"
        "border-radius:8px;margin-bottom:10px'>"
        "<b>&#8594; " + dv.title + "</b>"
        "<p style='font-size:13px;margin-top:6px;color:#444'>" + dv.suggestion + "</p></div>"
        for dv in d.development
    )
    topics_html = "".join(
        "<div style='background:#f7f6f2;border-radius:10px;padding:16px;margin-bottom:14px'>"
        "<div style='font-weight:700;color:#004a4e;margin-bottom:8px'>" + str(i) + ". " + t.title + "</div>"
        "<div style='background:#e0f0f0;border-left:3px solid #01696f;padding:6px 10px;margin:4px 0;"
        "border-radius:4px;font-style:italic;font-size:13px'>\"" + t.intro + "\"</div>"
        "<div style='background:#fdf8e1;border-left:3px solid #d19900;padding:6px 10px;margin:4px 0;"
        "border-radius:4px;font-size:13px'>Question: " + t.question + "</div>"
        "<div style='background:#fdf8e1;border-left:3px solid #d19900;padding:6px 10px;margin:4px 0;"
        "border-radius:4px;font-size:13px'>Follow-up: " + t.followup + "</div>"
        "<div style='background:#fdf8e1;border-left:3px solid #d19900;padding:6px 10px;margin:4px 0;"
        "border-radius:4px;font-size:13px'>Future: " + t.future + "</div></div>"
        for i, t in enumerate(d.conversation_topics, 1)
    )

    profile_cells = "".join(
        "<div style='background:white;padding:14px;border-radius:10px;border-left:4px solid #01696f'>"
        "<div style='font-size:11px;color:#5a5957;text-transform:uppercase'>" + label + "</div>"
        "<div style='font-size:15px;font-weight:600;margin-top:4px'>" + str(val) + "</div></div>"
        for label, val in [
            ("Employee ID", d.employee_id), ("Department", d.department), ("Position", d.position),
            ("Level", d.level), ("FTE", d.fte), ("Hire Date", d.hire_date)
        ]
    )

    parts = [
        "<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'>",
        "<title>Performance Report " + d.employee_name + "</title></head>",
        "<body style='font-family:Arial,sans-serif;background:#f7f6f2;color:#1a1a1a;margin:0;padding:0'>",
        "<div style='max-width:920px;margin:0 auto;padding:40px 32px'>",
        "<div style='background:#e0f0f0;border:1px solid #01696f;border-radius:8px;padding:12px 16px;"
        "margin-bottom:20px;font-size:13px;color:#004a4e'>",
        "<b>Save as PDF:</b> Ctrl+P (Windows) or Cmd+P (Mac) &rarr; Save as PDF</div>",
        "<div style='background:#a12c4a;color:white;text-align:center;padding:8px;font-size:12px;"
        "font-weight:600;border-radius:6px;margin-bottom:20px'>",
        "CONFIDENTIAL &mdash; NoRFood AG &mdash; For direct line managers only</div>",
        "<div style='background:#004a4e;color:white;padding:28px;border-radius:12px;margin-bottom:28px'>",
        "<h1 style='font-size:24px;font-weight:700;margin:0'>Performance Report &mdash; " + d.employee_name + "</h1>",
        "<p style='font-size:14px;opacity:0.8;margin:8px 0 0 0'>" + d.department + " &middot; " + d.position + " &middot; " + d.level + " &middot; FTE " + str(d.fte) + " &middot; Hired: " + d.hire_date + "</p>",
        "<p style='font-size:12px;opacity:0.6;margin:6px 0 0 0'>Status: " + d.status.upper() + " | ID: " + d.employee_id + "</p></div>",
        "<div style='display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:22px'>" + profile_cells + "</div>",
        wrap_section("&#128200; Performance Composite Score (PCS)",
            build_table(["Year", "PCS", "Dept. Avg", "Top 25%", "Delta", "Classification", "Trend"], pcs_rows)
            + pcs_chart + interpretation_box(d.pcs_interpretation)),
        wrap_section("&#128154; Engagement &amp; Training",
            build_table(["Year", "Engagement", "Dept. Avg", "Delta", "Training", "Potential"], eng_rows)
            + eng_chart + interpretation_box(d.engagement_interpretation)),
        wrap_section("&#128138; Absence Analysis",
            build_table(["Year", "Sick Days", "Episodes", "Dept. Avg", "Status"], abs_rows)
            + abs_chart + interpretation_box(d.absence_interpretation)),
        wrap_section("&#128176; Bonus Trend",
            build_table(["Year", "Bonus %", "Dept. Avg", "Delta", "Trend"], bon_rows)
            + bon_chart + interpretation_box(d.bonus_interpretation)),
        wrap_section("&#9888; Flight Risk Assessment",
            "<div style='border:3px solid " + rc + ";border-radius:10px;padding:18px'>"
            "<div style='font-size:20px;font-weight:700;color:" + rc + ";margin-bottom:10px'>"
            "FLIGHT RISK: " + d.flight_risk.upper() + "</div>"
            "<p style='font-size:13px;margin:5px 0'><b>Reason:</b> " + d.flight_risk_reason + "</p>"
            "<p style='font-size:13px;margin:5px 0'><b>Context:</b> " + d.flight_risk_context + "</p>"
            "<p style='font-size:13px;margin:5px 0'><b>Action:</b> " + d.flight_risk_action + "</p></div>"
        ),
        wrap_section("&#10003; Strengths &amp; &#8594; Development Areas", strengths_html + dev_html),
        wrap_section("&#128172; Conversation Guide", topics_html),
        wrap_section("&#128203; Data Notes",
            "<p style='font-size:13px;color:#555'>" + d.data_notes + "</p>"),
        "<div style='text-align:center;font-size:11px;color:#999;margin-top:32px;"
        "padding-top:14px;border-top:1px solid #ede9e3'>",
        "Generated by Panda Analyst &mdash; NoRFood AG HR Analytics &mdash; CONFIDENTIAL &mdash; GDPR Art. 9</div>",
        "</div></body></html>"
    ]
    return "".join(parts)
