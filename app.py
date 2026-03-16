"""
Google Maps Lead Scraper — Flask Application
Serves the dashboard UI and handles scraping + export API requests.
"""

import asyncio
import io
import json
import re
import threading
from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd

from scraper import scrape_google_maps
from email_scraper import scrape_emails_batch

app = Flask(__name__)

# Store latest scrape results in memory (per session in production you'd use a DB)
latest_results = []
scrape_status = {"running": False, "progress": 0, "total": 0, "message": "Idle"}


@app.route("/")
def index():
    """Serve the dashboard."""
    return render_template("index.html")


@app.route("/api/scrape", methods=["POST"])
def api_scrape():
    """Start a Google Maps scrape job."""
    global latest_results, scrape_status

    if scrape_status["running"]:
        return jsonify({"error": "A scrape is already running. Please wait."}), 429

    data = request.get_json()
    query = data.get("query", "").strip()
    location = data.get("location", "").strip()
    max_results = int(data.get("max_results", 20))
    scrape_emails = data.get("scrape_emails", True)

    if not query or not location:
        return jsonify({"error": "Both query and location are required."}), 400

    max_results = min(max(max_results, 1), 1000)

    def run_scrape():
        global latest_results, scrape_status
        scrape_status = {"running": True, "progress": 0, "total": max_results, "message": "Starting..."}

        def progress_cb(current, total, message):
            scrape_status["progress"] = current
            scrape_status["total"] = total
            scrape_status["message"] = message

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            results = loop.run_until_complete(scrape_google_maps(query, location, max_results, progress_cb))

            if scrape_emails and results:
                scrape_status["message"] = "Scraping emails from websites..."
                results = scrape_emails_batch(results)

            # Generate WhatsApp links
            for biz in results:
                # Prefer direct WhatsApp link from Maps, fallback to phone-based
                if biz.get("whatsapp_direct"):
                    biz["whatsapp_link"] = biz["whatsapp_direct"]
                else:
                    phone = biz.get("phone", "")
                    clean_phone = re.sub(r"[^\d+]", "", phone)
                    if clean_phone:
                        biz["whatsapp_link"] = f"https://wa.me/{clean_phone.lstrip('+')}"
                    else:
                        biz["whatsapp_link"] = ""
                biz["has_website"] = bool(biz.get("website", ""))

            latest_results = results
            scrape_status = {"running": False, "progress": len(results), "total": max_results, "message": f"Done! Found {len(results)} businesses."}
        except Exception as e:
            scrape_status = {"running": False, "progress": 0, "total": max_results, "message": f"Error: {str(e)}"}
            latest_results = []
        finally:
            loop.close()

    thread = threading.Thread(target=run_scrape, daemon=True)
    thread.start()

    return jsonify({"status": "started", "message": f"Scraping '{query}' in '{location}'..."})


@app.route("/api/status", methods=["GET"])
def api_status():
    """Return current scrape status and results if done."""
    response = {**scrape_status}
    if not scrape_status["running"] and latest_results:
        response["results"] = latest_results
    return jsonify(response)


@app.route("/api/export", methods=["POST"])
def api_export():
    """Export results as CSV or Excel."""
    data = request.get_json()
    fmt = data.get("format", "csv").lower()
    results = data.get("results", latest_results)

    if not results:
        return jsonify({"error": "No results to export."}), 400

    # Select and order columns for export
    export_columns = ["name", "category", "phone", "website", "facebook", "instagram", "email", "address", "rating", "reviews", "whatsapp_link", "maps_link"]
    df = pd.DataFrame(results)

    # Only keep columns that exist
    cols = [c for c in export_columns if c in df.columns]
    df = df[cols]

    # Rename for readability
    rename_map = {
        "name": "Business Name",
        "category": "Category",
        "phone": "Phone Number",
        "website": "Website",
        "facebook": "Facebook",
        "instagram": "Instagram",
        "email": "Email",
        "address": "Address",
        "rating": "Rating",
        "reviews": "Reviews",
        "whatsapp_link": "WhatsApp Link",
        "maps_link": "Google Maps Link",
    }
    df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns}, inplace=True)

    buf = io.BytesIO()
    if fmt == "xlsx":
        df.to_excel(buf, index=False, engine="openpyxl")
        buf.seek(0)
        return send_file(buf, download_name="leads.xlsx", as_attachment=True,
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        df.to_csv(buf, index=False)
        buf.seek(0)
        return send_file(buf, download_name="leads.csv", as_attachment=True, mimetype="text/csv")


if __name__ == "__main__":
    app.run(debug=True, port=5000)
