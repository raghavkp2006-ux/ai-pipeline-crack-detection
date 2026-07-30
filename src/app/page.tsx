"use client";

import { useState, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { 
  UploadCloud, 
  FileText, 
  AlertTriangle, 
  CheckCircle2, 
  Info, 
  Activity,
  Layers,
  ChevronDown
} from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

// Types
type Severity = "Low" | "Medium" | "High";

interface Defect {
  id: string;
  label: string;
  confidence: number;
  size: string;
  severity: Severity;
  bbox: { x: number; y: number; w: number; h: number }; // percentages
}

interface SessionRecord {
  id: string;
  imageName: string;
  defectType: string;
  severity: Severity;
  timestamp: string;
}

// No mock data - relies purely on /predict backend response

export default function Dashboard() {
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [analysisComplete, setAnalysisComplete] = useState(false);
  const [showOverlays, setShowOverlays] = useState(true);
  const [filterSeverity, setFilterSeverity] = useState<Severity | "All">("All");
  const [isSimulated, setIsSimulated] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFileSelect(e.dataTransfer.files[0]);
    }
  };

  const [defects, setDefects] = useState<Defect[]>([]);
  // Ephemeral history until Phase 4 (Persistence) is implemented. Resets on reload.
  const [history, setHistory] = useState<SessionRecord[]>([]);

  const handleFileSelect = (selectedFile: File) => {
    setFile(selectedFile);
    setAnalysisComplete(false);
    setDefects([]);
    setIsSimulated(false);
  };

  const analyzeFile = async () => {
    if (!file) return;
    setIsUploading(true);
    setAnalysisComplete(false);
    setUploadProgress(10);
    setDefects([]);

    // Extract natural image dimensions dynamically for accurate bounding box calculation
    // Note: Assuming a fixed 640x480 breaks for varying aspect ratios!
    const getImgDimensions = (file: File): Promise<{w: number, h: number}> => {
      return new Promise((resolve) => {
        const img = new window.Image();
        const objectUrl = URL.createObjectURL(file);
        img.onload = () => {
          resolve({ w: img.naturalWidth, h: img.naturalHeight });
          URL.revokeObjectURL(objectUrl);
        };
        img.src = objectUrl;
      });
    };

    const formData = new FormData();
    formData.append("file", file);

    try {
      setUploadProgress(40);
      const imgDimensions = await getImgDimensions(file);
      
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8080";
      const res = await fetch(`${apiUrl}/predict`, {
        method: "POST",
        body: formData
      });
      setUploadProgress(80);
      const data = await res.json();
      
      let topSeverity: Severity = "Low";
      let topDefectType = "None";

      if (data.defects && data.defects.length > 0) {
        // Map backend format to frontend Defect format using real natural dimensions
        const parsed = data.defects.map((d: any, idx: number) => {
          const x = (d.bbox_pixels[0] / imgDimensions.w) * 100;
          const y = (d.bbox_pixels[1] / imgDimensions.h) * 100;
          const w = ((d.bbox_pixels[2] - d.bbox_pixels[0]) / imgDimensions.w) * 100;
          const h = ((d.bbox_pixels[3] - d.bbox_pixels[1]) / imgDimensions.h) * 100;
          
          let severity: Severity = "Low";
          if (d.label.includes("shatter") || d.label.includes("fracture")) severity = "High";
          else if (d.label.includes("crack")) severity = "Medium";

          if (severity === "High" || (severity === "Medium" && topSeverity === "Low")) {
             topSeverity = severity;
             topDefectType = d.label;
          }

          return {
            id: `api_${idx}`,
            label: d.label,
            confidence: d.confidence_pct / 100,
            size: `${Math.max(d.physical_size_cm.width, d.physical_size_cm.height).toFixed(1)}cm`,
            severity,
            bbox: { x, y, w, h }
          };
        });
        
        setDefects(parsed);
      }
      
      // Append to ephemeral local history
      setHistory(prev => [{
        id: `s_${Date.now()}`,
        imageName: file.name,
        defectType: topDefectType,
        severity: topSeverity,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }, ...prev]);

      setUploadProgress(100);
      setAnalysisComplete(true);
      setIsSimulated(data.simulated === true);
      toast.success(`Analysis complete. Found ${data.defects?.length || 0} defects.`);
      if (data.simulated === true) {
        toast.warning("⚠️ Model unavailable — this result is SIMULATED, not a real detection.");
      }
    } catch (err: any) {
      toast.error("API Error: " + err.message);
    } finally {
      setIsUploading(false);
    }
  };

  const generateReport = async () => {
    if (!file) return;

    toast.promise(
      (async () => {
        const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8080";
        const res = await fetch(`${apiUrl}/generate_report`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            image_name: file.name,
            defects: defects,
            simulated: isSimulated,
            model_version: "YOLOv11n (nano)",
            dataset_note: "Trained on merged public datasets (sewer inspection, Roboflow PVC Pipe Defect, Plastic Defects) as pretraining warm-start; rover-specific fine-tuning pending."
          })
        });

        if (!res.ok) {
          throw new Error("Failed to generate report on backend.");
        }

        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `pipeline_inspection_report_${file.name.split('.')[0] || 'img'}.pdf`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
      })(),
      {
        loading: 'Generating maintenance report...',
        success: 'Report downloaded successfully!',
        error: 'Failed to generate report.',
      }
    );
  };

  const getSeverityColor = (severity: Severity) => {
    switch(severity) {
      case "Low": return "text-accent-green bg-accent-green/10 border-accent-green/20";
      case "Medium": return "text-accent-amber bg-accent-amber/10 border-accent-amber/20";
      case "High": return "text-accent-red bg-accent-red/10 border-accent-red/20";
    }
  };

  const filteredHistory = history.filter(h => filterSeverity === "All" || h.severity === filterSeverity);

  return (
    <div className="min-h-screen bg-background text-foreground p-6 md:p-12 font-sans selection:bg-accent-slate/30">
      <header className="max-w-7xl mx-auto flex justify-between items-center mb-10 border-b border-border pb-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-foreground flex items-center gap-3">
            <Activity className="w-8 h-8 text-accent-amber" />
            Nexus Inspection
          </h1>
          <p className="text-sm text-slate-400 mt-1">YOLOv11 Pipeline Defect Detection</p>
        </div>
        {analysisComplete && (
          <button 
            onClick={generateReport}
            disabled={isSimulated}
            title={isSimulated ? "Cannot generate report from simulated data" : undefined}
            className={cn(
              "group relative inline-flex items-center justify-center gap-2 px-6 py-2.5 text-sm font-medium text-white transition-all rounded-lg overflow-hidden",
              isSimulated ? "bg-slate-700 opacity-50 cursor-not-allowed" : "bg-accent-slate hover:bg-slate-600"
            )}
          >
            <span className="relative z-10 flex items-center gap-2">
              <FileText className="w-4 h-4" />
              Generate PDF Report
            </span>
            {!isSimulated && <div className="absolute inset-0 h-full w-0 bg-white/10 transition-all duration-300 ease-out group-hover:w-full"></div>}
          </button>
        )}
      </header>

      <main className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Left Column: Upload & Viewer */}
        <div className="lg:col-span-2 space-y-6">
          
          {/* Upload Zone */}
          {!analysisComplete && (
            <div 
              className="w-full bg-surface border-2 border-border rounded-2xl p-6"
            >
              <input 
                type="file" 
                ref={fileInputRef} 
                className="hidden" 
                accept="image/*"
                onChange={e => e.target.files && handleFileSelect(e.target.files[0])}
              />
              
              {!file && !isUploading && (
                <div className="flex flex-col items-center justify-center py-12 text-center">
                  <div className="p-4 bg-surface-hover rounded-full shadow-sm mb-4">
                    <UploadCloud className="w-8 h-8 text-slate-400" />
                  </div>
                  <h3 className="text-xl font-medium mb-6">Select a Pipeline Scan</h3>
                  <div className="flex gap-4">
                    <button 
                      onClick={() => fileInputRef.current?.click()}
                      className="px-6 py-3 bg-accent-slate hover:bg-slate-600 text-white font-medium rounded-lg transition-colors"
                    >
                      Pick from Gallery
                    </button>
                    {/* Simulated Capture Photo behavior by triggering the same file input */}
                    <button 
                      onClick={() => fileInputRef.current?.click()}
                      className="px-6 py-3 bg-transparent border-2 border-accent-slate text-slate-300 hover:bg-surface-hover font-medium rounded-lg transition-colors"
                    >
                      Capture Photo
                    </button>
                  </div>
                </div>
              )}

              {file && !isUploading && (
                <div className="flex flex-col items-center">
                  <h3 className="text-lg font-medium mb-4">Ready to Analyze</h3>
                  <div className="relative aspect-video w-full max-w-lg mb-6 bg-black rounded-lg overflow-hidden border border-border">
                    <img src={URL.createObjectURL(file)} alt="Preview" className="w-full h-full object-contain" />
                  </div>
                  <button 
                    onClick={analyzeFile}
                    className="px-8 py-3 bg-accent-amber hover:bg-amber-600 text-slate-900 font-bold rounded-lg transition-all shadow-[0_0_20px_rgba(245,158,11,0.3)] hover:shadow-[0_0_30px_rgba(245,158,11,0.5)] transform hover:-translate-y-1"
                  >
                    Analyze Image
                  </button>
                  <button 
                    onClick={() => setFile(null)}
                    className="mt-4 text-sm text-slate-400 hover:text-white transition-colors"
                  >
                    Cancel
                  </button>
                </div>
              )}

              {isUploading && (
                <div className="w-full max-w-md px-8 text-center mx-auto py-12">
                  <Activity className="w-8 h-8 text-accent-amber animate-pulse mx-auto mb-4" />
                  <p className="text-lg font-medium mb-6 text-foreground">Processing with YOLOv11...</p>
                  <div className="h-2 w-full bg-surface-hover rounded-full overflow-hidden">
                    <motion.div 
                      className="h-full bg-accent-amber"
                      initial={{ width: 0 }}
                      animate={{ width: `${uploadProgress}%` }}
                      transition={{ ease: "linear" }}
                    />
                  </div>
                  <p className="text-sm text-slate-400 mt-3">{uploadProgress}% complete</p>
                </div>
              )}
            </div>
          )}

          {/* Analysis Viewer */}
          <AnimatePresence>
            {analysisComplete && (
              <motion.div 
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="bg-surface border border-border rounded-2xl overflow-hidden shadow-sm"
              >
                <div className="px-6 py-4 border-b border-border flex justify-between items-center bg-background/50">
                  <h2 className="font-semibold flex items-center gap-2">
                    <Layers className="w-4 h-4 text-slate-400" />
                    Analysis Viewer
                    {isSimulated && (
                      <span className="ml-2 px-2 py-0.5 text-[10px] font-bold bg-accent-red/20 text-accent-red border border-accent-red/30 rounded">
                        SIMULATED — NOT REAL DATA
                      </span>
                    )}
                  </h2>
                  <button 
                    onClick={() => setShowOverlays(!showOverlays)}
                    className={cn(
                      "text-xs px-3 py-1.5 rounded-md font-medium transition-colors border",
                      showOverlays ? "bg-accent-slate text-white border-transparent" : "bg-transparent text-slate-400 border-border hover:bg-surface-hover"
                    )}
                  >
                    {showOverlays ? 'Hide Overlays' : 'Show Overlays'}
                  </button>
                </div>
                
                <div className="relative aspect-video bg-black/90 w-full overflow-hidden flex items-center justify-center">
                  {/* Placeholder for uploaded image */}
                  {file && <img src={URL.createObjectURL(file)} alt="Pipeline Scan" className="max-w-full max-h-full object-contain opacity-60" />}
                  {!file && <div className="text-slate-600">No Image Source</div>}
                  
                  {/* Bounding Boxes */}
                  <AnimatePresence>
                    {showOverlays && defects.map((defect) => (
                      <motion.div
                        key={defect.id}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className={cn(
                          "absolute border-2 shadow-[0_0_15px_rgba(0,0,0,0.5)] flex flex-col justify-end",
                          defect.severity === "High" ? "border-accent-red" : 
                          defect.severity === "Medium" ? "border-accent-amber" : "border-accent-green"
                        )}
                        style={{
                          left: `${defect.bbox.x}%`,
                          top: `${defect.bbox.y}%`,
                          width: `${defect.bbox.w}%`,
                          height: `${defect.bbox.h}%`,
                        }}
                      >
                        <div className={cn(
                          "absolute -top-6 left-[-2px] text-[10px] font-bold px-2 py-0.5 text-white whitespace-nowrap",
                          defect.severity === "High" ? "bg-accent-red" : 
                          defect.severity === "Medium" ? "bg-accent-amber" : "bg-accent-green"
                        )}>
                          {defect.label} {(defect.confidence * 100).toFixed(0)}%
                        </div>
                      </motion.div>
                    ))}
                  </AnimatePresence>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Right Column: Metrics */}
        <div className="space-y-6">
          <div className="bg-surface rounded-2xl border border-border p-6 shadow-sm">
            <h3 className="font-semibold text-lg mb-6 flex items-center gap-2">
              <Info className="w-5 h-5 text-slate-400" />
              Defect Metrics
            </h3>
            
            {analysisComplete ? (
              <div className="space-y-4">
                <h3 className="text-lg font-semibold mb-4">Detected Defects</h3>
                {defects.length === 0 ? (
                  <div className="text-slate-400">No defects found.</div>
                ) : defects.map(defect => (
                  <div key={defect.id} className="p-4 rounded-xl bg-background/50 border border-border hover:border-slate-400 transition-colors group">
                    <div className="flex justify-between items-start mb-2">
                      <span className="font-medium">{defect.label}</span>
                      <span className={cn("text-xs px-2 py-1 rounded-md border font-semibold", getSeverityColor(defect.severity))}>
                        {defect.severity}
                      </span>
                    </div>
                    <div className="flex justify-between text-sm text-slate-400">
                      <span>Confidence: {(defect.confidence * 100).toFixed(1)}%</span>
                      <span>Size: <span className="text-foreground font-medium">{defect.size}</span></span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="h-40 flex flex-col items-center justify-center text-slate-500 border-2 border-dashed border-border rounded-xl">
                <CheckCircle2 className="w-6 h-6 mb-2 opacity-50" />
                <p className="text-sm">Awaiting scan data...</p>
              </div>
            )}
          </div>
        </div>

        {/* Full Width: Data Table */}
        <div className="lg:col-span-3">
          <div className="bg-surface border border-border rounded-2xl overflow-hidden shadow-sm">
            <div className="px-6 py-5 border-b border-border flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <h3 className="font-semibold text-lg">Session History</h3>
              <div className="flex items-center gap-2 text-sm">
                <span className="text-slate-400">Filter:</span>
                {(["All", "Low", "Medium", "High"] as const).map(sev => (
                  <button
                    key={sev}
                    onClick={() => setFilterSeverity(sev)}
                    className={cn(
                      "px-3 py-1.5 rounded-lg border transition-all",
                      filterSeverity === sev 
                        ? "bg-foreground text-background border-foreground" 
                        : "bg-background border-border hover:bg-surface-hover text-slate-400"
                    )}
                  >
                    {sev}
                  </button>
                ))}
              </div>
            </div>
            
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-border bg-background/50 text-sm text-slate-400">
                    <th className="py-4 px-6 font-medium">Image ID</th>
                    <th className="py-4 px-6 font-medium">Defect Type</th>
                    <th className="py-4 px-6 font-medium">Severity</th>
                    <th className="py-4 px-6 font-medium">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="text-sm divide-y divide-border">
                  {filteredHistory.map(record => (
                    <tr key={record.id} className="hover:bg-surface-hover transition-colors group">
                      <td className="py-4 px-6 font-medium flex items-center gap-3">
                        <div className="w-10 h-10 rounded bg-slate-800 flex items-center justify-center border border-border overflow-hidden">
                          <AlertTriangle className="w-4 h-4 text-slate-500" />
                        </div>
                        {record.imageName}
                      </td>
                      <td className="py-4 px-6 text-slate-300">{record.defectType}</td>
                      <td className="py-4 px-6">
                         <span className={cn("text-xs px-2.5 py-1 rounded-md border font-medium", getSeverityColor(record.severity))}>
                          {record.severity}
                        </span>
                      </td>
                      <td className="py-4 px-6 text-slate-400">{record.timestamp}</td>
                    </tr>
                  ))}
                  {filteredHistory.length === 0 && (
                    <tr>
                      <td colSpan={4} className="py-8 text-center text-slate-500">
                        No records match the selected filter.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>

      </main>
    </div>
  );
}
