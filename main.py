import os
import sqlite3

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from openai import OpenAI


# ENVIRONMENT
load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

MODEL = os.getenv("OPENAI_MODEL", "gpt-5.5")

app = FastAPI(title="AI Financial Report Analyst")


# DATABASE
def get_db():

    return sqlite3.connect("financial.db")


def create_database():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT,
            report TEXT,
            analysis TEXT
        )
    """)

    conn.commit()
    conn.close()


create_database()


# REQUEST MODEL
class ReportRequest(BaseModel):

    company: str
    report: str


# SAVE ANALYSIS
def save_report(company, report, analysis):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO reports
        (company, report, analysis)
        VALUES (?, ?, ?)
    """, (company, report, analysis))

    conn.commit()
    conn.close()


# FINANCIAL ANALYSIS
@app.post("/analyze")
def analyze_report(request: ReportRequest):

    if not request.report.strip():

        raise HTTPException(
            status_code=400,
            detail="Financial report cannot be empty"
        )

    instructions = """
    You are an AI Financial Report Analyst.

    Analyze the financial information provided by the user.

    Include these sections:

    1. Executive Summary
    2. Revenue Analysis
    3. Profitability Analysis
    4. Financial Strengths
    5. Financial Weaknesses
    6. Potential Financial Risks
    7. Important Observations
    8. Final Summary

    Rules:

    - Use only the supplied financial information.
    - Never invent financial numbers.
    - Clearly identify missing information.
    - Explain financial terms in simple language.
    - Distinguish facts from assumptions.
    - Do not provide buy or sell recommendations.
    - Do not claim to audit or verify the report.
    """

    try:

        response = client.responses.create(

            model=MODEL,

            instructions=instructions,

            input=f"""
            Company Name: {request.company}

            Financial Report:

            {request.report}
            """
        )

        analysis = response.output_text

        save_report(
            request.company,
            request.report,
            analysis
        )

        return {
            "company": request.company,
            "analysis": analysis,
            "status": "Success"
        }

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Financial analysis failed. Check API configuration."
        )


# VIEW PREVIOUS REPORTS
@app.get("/reports")
def get_reports():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, company, analysis
        FROM reports
        ORDER BY id DESC
    """)

    reports = cursor.fetchall()

    conn.close()

    return {
        "total_reports": len(reports),
        "reports": reports
    }


# VIEW SINGLE REPORT
@app.get("/reports/{report_id}")
def get_report(report_id: int):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM reports
        WHERE id = ?
    """, (report_id,))

    report = cursor.fetchone()

    conn.close()

    if not report:

        raise HTTPException(
            status_code=404,
            detail="Report not found"
        )

    return {
        "id": report[0],
        "company": report[1],
        "original_report": report[2],
        "analysis": report[3]
    }


# HOME
@app.get("/")
def home():

    return {
        "message": "AI Financial Report Analyst is running"
    }