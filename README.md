# 📍 LeadScraper — Google Maps Lead Generator

A powerful, browser-based lead generation tool that scrapes business data from Google Maps. Built with **Flask**, **Playwright**, and **BeautifulSoup**, LeadScraper automates the process of finding potential clients by extracting names, phone numbers, emails, websites, social media links, and more — all from a sleek web dashboard.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.0-000000?logo=flask&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-1.49.1-2EAD33?logo=playwright&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue)

---

## ✨ Features

| Feature                         | Description                                                                 |
| ------------------------------- | --------------------------------------------------------------------------- |
| 🔍 **Google Maps Scraping**     | Search for any business type in any location worldwide                      |
| 📧 **Email Extraction**         | Automatically visits business websites and scrapes email addresses          |
| 📱 **WhatsApp Links**           | Generates direct WhatsApp message links from phone numbers                  |
| 📘 **Social Media Detection**   | Classifies URLs into Facebook, Instagram, WhatsApp, or real website links   |
| 📊 **Export to CSV / Excel**    | One-click download of all scraped leads in `.csv` or `.xlsx` format         |
| 🛡️ **Anti-Detection**          | Rotating user agents, adaptive delays, cooldown pauses, and stealth mode   |
| 📈 **Real-Time Progress**       | Live status updates and progress bar during scraping                        |
| 🎨 **Modern Dashboard UI**      | Dark-themed, responsive web interface with smooth animations                |

---

## 📂 Project Structure

```
google-maps-scraper/
├── app.py                 # Flask application (API routes & server)
├── scraper.py             # Core Google Maps scraping engine (Playwright)
├── email_scraper.py       # Email extraction from business websites
├── requirements.txt       # Python dependencies
├── templates/
│   └── index.html         # Dashboard HTML template
├── static/
│   ├── styles.css         # Dashboard styling (dark theme)
│   └── script.js          # Frontend logic (API calls, UI updates)
└── venv/                  # Python virtual environment
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+** installed on your system
- **Git** (optional, for cloning)

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/google-maps-scraper.git
cd google-maps-scraper
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it:

- **Windows:**
  ```bash
  venv\Scripts\activate
  ```
- **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright Browsers

Playwright requires browser binaries to run. Install them with:

```bash
playwright install chromium
```

### 5. Run the Application

```bash
python app.py
```

The dashboard will be available at **http://127.0.0.1:5000**

---

## 🖥️ Usage

1. Open **http://127.0.0.1:5000** in your browser.
2. Enter a **Business Type** (e.g., `"Construction Company"`, `"Restaurant"`, `"Dentist"`).
3. Enter a **Location** (e.g., `"Dubai"`, `"Kuala Lumpur"`, `"New York"`).
4. Set the **Max Results** (up to 1000).
5. Optionally check **"Also scrape emails from websites"** to extract emails.
6. Click **Start Scraping** and watch the progress in real time.
7. Once complete, browse the results in the table and **export as CSV or Excel**.

---

## 🔌 API Endpoints

LeadScraper exposes the following REST API endpoints:

### `POST /api/scrape`

Start a new scraping job.

**Request Body (JSON):**

```json
{
  "query": "Construction Company",
  "location": "Dubai",
  "max_results": 20,
  "scrape_emails": true
}
```

**Response:**

```json
{
  "status": "started",
  "message": "Scraping 'Construction Company' in 'Dubai'..."
}
```

### `GET /api/status`

Check the current scrape status and retrieve results when complete.

**Response (in progress):**

```json
{
  "running": true,
  "progress": 8,
  "total": 20,
  "message": "Scraped 8/20: ABC Construction LLC"
}
```

**Response (complete):**

```json
{
  "running": false,
  "progress": 20,
  "total": 20,
  "message": "Done! Found 20 businesses.",
  "results": [ ... ]
}
```

### `POST /api/export`

Export scraped results as CSV or Excel.

**Request Body (JSON):**

```json
{
  "format": "csv"
}
```

Supported formats: `"csv"`, `"xlsx"`

---

## 📦 Dependencies

| Package          | Version   | Purpose                                    |
| ---------------- | --------- | ------------------------------------------ |
| `flask`          | 3.1.0     | Web framework for the dashboard & API      |
| `playwright`     | 1.49.1    | Browser automation for Google Maps scraping |
| `beautifulsoup4` | 4.12.3    | HTML parsing for email extraction          |
| `pandas`         | 2.2.3     | Data manipulation and export (CSV/Excel)   |
| `openpyxl`       | 3.1.5     | Excel file export support                  |
| `requests`       | 2.32.3    | HTTP requests for email scraping           |
| `lxml`           | 5.3.0     | Fast HTML parser backend for BeautifulSoup |

---

## 🛡️ Anti-Detection Measures

The scraper includes several techniques to minimize the risk of being blocked by Google:

- **User Agent Rotation** — randomly selects from a pool of 8 real Chrome/Safari user agents per session
- **Adaptive Delays** — pauses between actions increase as more results are scraped (2–8 seconds)
- **Cooldown Pauses** — takes a 15–30 second break every 25 results
- **Stealth Mode** — disables `navigator.webdriver` and Blink automation detection flags
- **Headless Chrome** — runs with `--no-sandbox` and `--disable-dev-shm-usage` for stability

> ⚠️ **Note:** Despite these measures, scraping Google Maps at high volumes may still result in rate limiting or CAPTCHAs. Use responsibly and consider adding proxy rotation for large-scale scraping.

---

## 📤 Exported Data Fields

When you export to CSV or Excel, the following columns are included:

| Column             | Description                                      |
| ------------------ | ------------------------------------------------ |
| Business Name      | Name of the business                             |
| Category           | Business category (e.g., "Contractor")           |
| Phone Number       | Phone number                                     |
| Website            | Business website URL                             |
| Facebook           | Facebook page link (if detected)                 |
| Instagram          | Instagram profile link (if detected)             |
| Email              | Email addresses scraped from the website         |
| Address            | Physical address                                 |
| Rating             | Google Maps star rating                          |
| Reviews            | Number of Google reviews                         |
| WhatsApp Link      | Direct `wa.me` link for messaging                |
| Google Maps Link   | Direct link to the business on Google Maps       |

---

## 🧠 How It Works

```
┌──────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   User fills │     │  Flask receives   │     │  Playwright opens│
│   the form   │────▶│  API request      │────▶│  Google Maps     │
│   (Browser)  │     │  (app.py)         │     │  (scraper.py)    │
└──────────────┘     └──────────────────┘     └────────┬─────────┘
                                                       │
                                                       ▼
                                              ┌──────────────────┐
                                              │  Scrolls feed &  │
                                              │  clicks listings │
                                              │  to extract data │
                                              └────────┬─────────┘
                                                       │
                                                       ▼
                                              ┌──────────────────┐
                                              │  Email scraper   │
                                              │  visits websites │
                                              │ (email_scraper.py│
                                              └────────┬─────────┘
                                                       │
                                                       ▼
                                              ┌──────────────────┐
                                              │  Results shown   │
                                              │  in dashboard &  │
                                              │  ready to export │
                                              └──────────────────┘
```

1. **User submits a search** via the dashboard form.
2. **Flask** receives the request and spawns a background thread.
3. **Playwright** launches a headless Chromium browser, navigates to Google Maps, and searches for the query.
4. The scraper **scrolls through the results feed**, clicking on each listing to extract detailed business information.
5. Extracted URLs are **classified** as websites, Facebook, Instagram, or WhatsApp links.
6. If enabled, the **email scraper** visits each business website and common contact pages to find email addresses.
7. **Results are returned** to the dashboard with real-time progress updates.
8. Users can **export** the final data as CSV or Excel.

---

## ⚙️ Configuration

You can adjust the following settings directly in the source code:

| Setting              | File          | Default | Description                              |
| -------------------- | ------------- | ------- | ---------------------------------------- |
| Server port          | `app.py`      | `5000`  | Flask server port                        |
| Debug mode           | `app.py`      | `True`  | Enable/disable Flask debug mode          |
| Max results cap      | `app.py`      | `1000`  | Maximum allowed scrape results           |
| Cooldown interval    | `scraper.py`  | `25`    | Pause every N results                    |
| Cooldown duration    | `scraper.py`  | `15–30s`| Random pause duration range              |
| Contact page paths   | `email_scraper.py` | 6 paths | Pages to visit for email extraction |
| HTTP timeout         | `email_scraper.py` | `10s`  | Timeout for email scraping requests     |

---

## 🤝 Contributing

Contributions are welcome! Here are some ideas:

- 🌐 Add **proxy rotation** support for large-scale scraping
- 🧪 Add **unit tests** for the scraper and email extraction
- 🗄️ Add **database storage** (SQLite/PostgreSQL) for persistent results
- 🔄 Add **scheduling** for recurring scrape jobs
- 📱 Make the dashboard **mobile-responsive**
- 🌍 Add **multi-language** support for search results

---

## ⚠️ Disclaimer

This tool is intended for **educational and legitimate business purposes only**. Scraping Google Maps may violate Google's Terms of Service. Use responsibly and at your own risk. The authors are not responsible for any misuse of this software.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  Built with ❤️ using Python, Flask & Playwright
</p>
