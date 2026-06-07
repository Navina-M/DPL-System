import os
import uuid
import json
from datetime import datetime
from pathlib import Path
from flask import (
    Flask, render_template, request, jsonify,
    send_file
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

from utils.extractor import extract_text
from utils.detector import detect_sensitive_info, redact_text, highlight_text
from utils.ner import run_ner
from utils.report_pdf import generate_pdf_report

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dlp-secret-2026")

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///dlp_history.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class ScanHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(50), nullable=False)
    risk_score = db.Column(db.Integer, default=0)
    risk_level = db.Column(db.String(50), nullable=False)
    detections_summary = db.Column(db.Text, nullable=False) 
    scan_time = db.Column(db.DateTime, default=datetime.utcnow)

UPLOAD_FOLDER = Path("static/uploads")
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

ALLOWED_EXTENSIONS = {"pdf", "doc", "docx", "jpg", "jpeg", "png", "bmp", "tiff"}

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def index():
    all_scans = ScanHistory.query.order_by(ScanHistory.scan_time.desc()).all()
    total_files = len(all_scans)
    avg_score = sum([s.risk_score for s in all_scans]) / total_files if total_files > 0 else 0
    
    # FIX: Correctly unpacks nested dictionary payloads to calculate dynamic categories without crashing
    category_metrics = {}
    for scan in all_scans:
        try:
            summary = json.loads(scan.detections_summary)
            for rule_key, data_node in summary.items():
                if isinstance(data_node, dict) and "category" in data_node:
                    cat_name = data_node["category"]
                    count_val = data_node.get("count", 0)
                    category_metrics[cat_name] = category_metrics.get(cat_name, 0) + count_val
        except Exception:
            continue
    most_common = max(category_metrics, key=category_metrics.get) if category_metrics else "None"

    return render_template("index.html", 
                           total_files=total_files, 
                           avg_score=round(avg_score, 2), 
                           most_common=most_common,
                           recent_scans=all_scans[:5])

@app.route("/scan", methods=["POST"])
def scan():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": f"File type not supported. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"}), 400

    original_name = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4().hex}_{original_name}"
    filepath = UPLOAD_FOLDER / unique_name

    try:
        file.save(str(filepath))
        text, file_type = extract_text(str(filepath), original_name)

        if not text or text.startswith("["):
            return jsonify({"error": text or "Could not extract text from file."}), 422

        detection_result = detect_sensitive_info(text)
        ner_result = run_ner(text)
        highlighted_html = highlight_text(text, detection_result["matches_map"])
        redacted_text = redact_text(text, detection_result["matches_map"])

        current_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        new_record = ScanHistory(
            filename=original_name,
            file_type=file_type.upper(),
            risk_score=detection_result["total_score"],
            risk_level=detection_result["risk_level"],
            detections_summary=json.dumps(detection_result["detections"])
        )
        db.session.add(new_record)
        db.session.commit()

        # FIX: Slices are removed to keep markup tags uncorrupted and elements tracking cleanly
        return jsonify({
            "filename": original_name,
            "file_type": file_type,
            "text_preview": text,
            "highlighted_html": highlighted_html,
            "redacted_text": redacted_text,
            "detections": detection_result["detections"],
            "categories": detection_result["categories"],
            "total_score": detection_result["total_score"],
            "risk_level": detection_result["risk_level"],
            "ner_results": ner_result,
            "scan_time": current_timestamp,
            "temp_file": unique_name,
        })

    except Exception as e:
        return jsonify({"error": f"Processing error: {str(e)}"}), 500
    finally:
        # FIX: The asset path is verified and unlinked cleanly after database assignment runs complete
        if filepath.exists():
            try:
                filepath.unlink()
            except Exception:
                pass

@app.route("/download-report", methods=["POST"])
def download_report():
    data = request.get_json(force=True)
    if not data:
        return jsonify({"error": "No data provided."}), 400

    try:
        pdf_buffer = generate_pdf_report(
            filename=data.get("filename", "unknown"),
            file_type=data.get("file_type", "unknown"),
            detections=data.get("detections", {}),
            categories=data.get("categories", {}),
            total_score=data.get("total_score", 0),
            risk_level=data.get("risk_level", "Low"),
            ner_results=data.get("ner_results", {}),
        )

        report_name = f"DLP_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name=report_name,
            mimetype="application/pdf",
        )
    except Exception as e:
        return jsonify({"error": f"Report generation error: {str(e)}"}), 500

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)