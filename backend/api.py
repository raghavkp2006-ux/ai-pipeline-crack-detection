import os
import io
import uuid
import json
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any

# Load environment variables
load_dotenv()

# TODO (Phase 4): Wire this SQLite URL to store prediction session history
# DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./inspections.db")

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

from inference import run_inference, get_model_status, ModelNotAvailableError

# Create temp directory for uploads if it doesn't exist
TEMP_DIR = "temp_uploads"
os.makedirs(TEMP_DIR, exist_ok=True)

app = FastAPI(title="Pipeline Defect Detection API")

# Allow CORS for Next.js frontend
# Load FRONTEND_ORIGINS from env, defaulting to localhost if absent
origins_str = os.getenv("FRONTEND_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
origins = [origin.strip() for origin in origins_str.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/ping")
def read_root():
    status = get_model_status()
    return {
        "message": "DCS API is running",
        "model_loaded": status.get("model_loaded", False),
        "model_load_error": status.get("model_load_error"),
        "simulation_allowed": status.get("simulation_allowed", False)
    }


@app.get("/health")
def health_check():
    """
    Returns the real system state including model load status and database connectivity.
    """
    status = get_model_status()
    status["database_url"] = "Phase 4 TODO"
    return status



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
        try:
            inference_result = run_inference(temp_path)
        except ModelNotAvailableError as e:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            return JSONResponse(
                status_code=503,
                content={"status": "error", "detail": str(e), "error_type": "model_unavailable"}
            )
            
        results = inference_result["defects"]
        
        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        return JSONResponse(content={
            "status": "success", 
            "defects": results,
            "simulated": inference_result.get("simulated", False)
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ReportRequest(BaseModel):
    image_name: str
    defects: List[Dict[str, Any]]
    model_version: str = "YOLOv11n (nano)"
    dataset_note: str = "Trained on merged public datasets (sewer inspection, Roboflow PVC Pipe Defect, Plastic Defects) as pretraining warm-start; rover-specific fine-tuning pending."
    simulated: bool = False


@app.post("/generate_report")
async def generate_report_endpoint(payload: ReportRequest):
    """
    Accepts JSON inference data and generates a PDF maintenance report.
    """
    if payload.simulated:
        raise HTTPException(
            status_code=409,
            detail="Cannot generate report: last inference ran in simulation mode, not real model inference."
        )
        
    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name='CenterHeading', parent=styles['Heading1'], alignment=1))
        styles.add(ParagraphStyle(name='SectionHeading', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=13, textColor=colors.HexColor('#475569'), spaceBefore=12, spaceAfter=6))
        
        Story = []
        
        # Title
        Story.append(Paragraph("Pipeline Maintenance Report", styles['CenterHeading']))
        Story.append(Spacer(1, 12))
        
        # Metadata
        Story.append(Paragraph(f"<b>Date Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        Story.append(Paragraph(f"<b>Image Scan ID:</b> {payload.image_name}", styles['Normal']))
        Story.append(Paragraph(f"<b>Total Defects Found:</b> {len(payload.defects)}", styles['Normal']))
        Story.append(Paragraph(f"<b>Model Version:</b> {payload.model_version}", styles['Normal']))
        Story.append(Paragraph(f"<b>Dataset Note:</b> {payload.dataset_note}", styles['Normal']))
        Story.append(Spacer(1, 12))
        
        # Methodology
        Story.append(Paragraph("Methodology", styles['SectionHeading']))
        methodology_text = (
            "Detection performed via YOLOv11n single-stage object detection (real-time optimized). "
            "Physical size estimated via focal-length-based calibration (Real_Size = Pixel_Size &times; Distance / Focal_Length_px). "
            "This approach prioritizes inference speed over the segmentation-based precision used in some published approaches "
            "(PIRM+CNN, superpixel-CAM, GCN-based methods)."
        )
        Story.append(Paragraph(methodology_text, styles['Normal']))
        Story.append(Spacer(1, 12))
        
        if payload.defects:
            Story.append(Paragraph("Defects", styles['SectionHeading']))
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
            
        Story.append(Spacer(1, 24))
        
        # Known Limitations
        Story.append(Paragraph("Known Limitations", styles['SectionHeading']))
        limitations_text = (
            "The <i>scuff</i> defect class has limited training examples and may have reduced detection reliability. "
            "Physical size estimates depend on calibrated distance/focal-length parameters and assume the reference measurement matches actual capture conditions. "
            "Model has been pretrained on public datasets and not yet fine-tuned on rover-specific footage from the deployment environment."
        )
        Story.append(Paragraph(limitations_text, styles['Normal']))
        Story.append(Spacer(1, 24))
        
        # Footer
        footer_style = ParagraphStyle(name='Footer', parent=styles['Normal'], alignment=1, fontSize=8, textColor=colors.gray)
        Story.append(Paragraph("Report generated by DCS (Defect Classification System) — for academic/research review purposes.", footer_style))
            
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
    uvicorn.run("api:app", host="0.0.0.0", port=8080, reload=True)
