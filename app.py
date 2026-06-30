"""
============================================================
  CodeAlpha Task Automator
  Flask Web Application — v2
============================================================
"""

from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
import os, re, requests
from bs4 import BeautifulSoup
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["OUTPUT_FOLDER"] = "outputs"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

os.makedirs("uploads", exist_ok=True)
os.makedirs("outputs", exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


# ── Serve output files (for image preview) ──
@app.route("/outputs/<path:filename>")
def serve_output(filename):
    return send_from_directory("outputs", filename)


# ── TOOL 1: JPG Organizer ──
@app.route("/organize-jpg", methods=["POST"])
def organize_jpg():
    files     = request.files.getlist("files")
    moved     = []
    skipped   = []
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest_dir  = os.path.join("outputs", f"jpg_organized_{timestamp}")
    os.makedirs(dest_dir, exist_ok=True)

    for file in files:
        filename = secure_filename(file.filename)
        if filename.lower().endswith((".jpg", ".jpeg")):
            file.save(os.path.join(dest_dir, filename))
            moved.append(filename)
        else:
            skipped.append(filename)

    return jsonify({
        "success": True,
        "moved":   moved,
        "skipped": skipped,
        "total":   len(moved),
        "dest":    dest_dir,
        "message": f"✅ {len(moved)} JPG file(s) organized successfully!"
    })


# ── Get images from folder for preview ──
@app.route("/get-folder-images", methods=["POST"])
def get_folder_images():
    data   = request.get_json()
    folder = data.get("path", "").replace("\\", "/")
    images = []

    if os.path.exists(folder):
        for f in os.listdir(folder):
            if f.lower().endswith((".jpg", ".jpeg")):
                url_path = "/outputs/" + folder.replace("outputs/", "") + "/" + f
                images.append({"name": f, "url": url_path})

    return jsonify({"images": images})


# ── TOOL 2: Email Extractor ──
@app.route("/extract-emails", methods=["POST"])
def extract_emails():
    file = request.files.get("txtfile")
    if not file:
        return jsonify({"success": False, "message": "No file uploaded!"})

    content   = file.read().decode("utf-8", errors="ignore")
    pattern   = r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
    emails    = list(set(re.findall(pattern, content)))
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path  = os.path.join("outputs", f"emails_{timestamp}.txt")

    with open(out_path, "w") as f:
        f.write(f"Email Extraction Report\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Total Emails Found: {len(emails)}\n")
        f.write("=" * 40 + "\n\n")
        for email in sorted(emails):
            f.write(email + "\n")

    return jsonify({
        "success": True,
        "emails":  sorted(emails),
        "total":   len(emails),
        "file":    out_path,
        "message": f"✅ {len(emails)} email(s) extracted successfully!"
    })


@app.route("/download-emails/<filename>")
def download_emails(filename):
    path = os.path.join("outputs", filename)
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    return "File not found", 404


# ── TOOL 3: Web Scraper ──
@app.route("/scrape", methods=["POST"])
def scrape():
    data = request.get_json()
    url  = data.get("url", "").strip()

    if not url:
        return jsonify({"success": False, "message": "Please enter a URL!"})
    if not url.startswith("http"):
        url = "https://" + url

    try:
        headers  = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=8)
        soup     = BeautifulSoup(response.text, "html.parser")

        title       = soup.title.string.strip() if soup.title else "No title found"
        description = ""
        desc_tag    = soup.find("meta", attrs={"name": "description"})
        if desc_tag:
            description = desc_tag.get("content", "")

        h1s = [h.get_text(strip=True) for h in soup.find_all("h1")[:5]]
        h2s = [h.get_text(strip=True) for h in soup.find_all("h2")[:5]]

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path  = os.path.join("outputs", f"scraped_{timestamp}.txt")

        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"Web Scraping Report\n")
            f.write(f"Generated : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"URL       : {url}\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"TITLE:\n{title}\n\n")
            f.write(f"DESCRIPTION:\n{description or 'N/A'}\n\n")
            f.write("H1 HEADINGS:\n")
            for h in h1s: f.write(f"  - {h}\n")
            f.write("\nH2 HEADINGS:\n")
            for h in h2s: f.write(f"  - {h}\n")

        return jsonify({
            "success":     True,
            "title":       title,
            "description": description,
            "h1s":         h1s,
            "h2s":         h2s,
            "url":         url,
            "file":        f"scraped_{timestamp}.txt",
            "message":     "✅ Website scraped successfully!"
        })

    except Exception as e:
        return jsonify({"success": False, "message": f"❌ Error: {str(e)}"})


@app.route("/download-scraped/<filename>")
def download_scraped(filename):
    path = os.path.join("outputs", filename)
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    return "File not found", 404


if __name__ == "__main__":
    app.run(debug=True)