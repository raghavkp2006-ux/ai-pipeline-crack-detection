import os
import io
import uuid
import json
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any

# Load environment variables
load_dotenv()

# Hypothetical database URL loaded securely
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./inspections.db")

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

from inference import run_inference

# Create temp directory for uploads if it doesn't exist
TEMP_DIR = "temp_uploads"
os.makedirs(TEMP_DIR, exist_ok=True)

app = FastAPI(title="Pipeline Defect Detection API")

# Allow CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/ping")
def read_root():
    return {"message": "DCS API is running"}

app.mount("/", StaticFiles(directory="static", html=True), name="static")


@app.post("/predict")
async def predict_endpoint(file: UploadFile = File(...)):
    """
    Accepts an uploaded image, runs YOLOv11 inference, and returns defect details.
    """
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File provided is not an image.")
        
    try:
        # Save file to temp dir
        file_id = str(uuid.uuid4())
        file_ext = os.path.splitext(file.filename)[1]
        if not file_ext:
            file_ext = ".jpg"
            
        temp_path = os.path.join(TEMP_DIR, f"{file_id}{file_ext}")
        
        with open(temp_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
            
        # Run inference
        inference_result = run_inference(temp_path)
        results = inference_result["defects"]
        
        # Clean up temp file
        os.remove(temp_path)
        
        return JSONResponse(content={"status": "success", "defects": results})
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ReportRequest(BaseModel):
    image_name: str
    defects: List[Dict[str, Any]]


@app.post("/generate_report")
async def generate_report_endpoint(payload: ReportRequest):
    """
    Accepts JSON inference data and generates a PDF maintenance report.
    """
    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name='CenterHeading', parent=styles['Heading1'], alignment=1))
        
        Story = []
        
        # Title
        Story.append(Paragraph("Pipeline Maintenance Report", styles['CenterHeading']))
        Story.append(Spacer(1, 12))
        
        # Metadata
        Story.append(Paragraph(f"<b>Date Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        Story.append(Paragraph(f"<b>Image Scan ID:</b> {payload.image_name}", styles['Normal']))
        Story.append(Paragraph(f"<b>Total Defects Found:</b> {len(payload.defects)}", styles['Normal']))
        Story.append(Spacer(1, 24))
        
        if payload.defects:
            # Table Data
            data = [["Label", "Confidence", "Physical Size", "Severity"]]
            for d in payload.defects:
                data.append([
                    d.get("label", "Unknown"),
                    f"{float(d.get('confidence', 0)) * 100:.1f}%",
                    d.get("size", "N/A"),
                    d.get("severity", "Unknown")
                ])
                
            # Table Style
            table = Table(data, colWidths=[120, 100, 100, 100])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#475569')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            
            Story.append(table)
        else:
            Story.append(Paragraph("No defects detected in this scan. Pipeline segment appears healthy.", styles['Normal']))
            
        # Build PDF
        doc.build(Story)
        buffer.seek(0)
        
        return StreamingResponse(
            buffer, 
            media_type="application/pdf", 
            headers={"Content-Disposition": f"attachment; filename=maintenance_report_{payload.image_name}.pdf"}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
