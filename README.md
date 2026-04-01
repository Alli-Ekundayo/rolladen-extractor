# Rolladen PDF Extractor

An AI-powered web application that extracts structured data from German roller-shutter order forms (Bestellung für Rolladen) and maps them to a structured TXT output, following the AI Assessment mapping rules.

---

## What It Does

1. **Upload** — accepts a PDF roller-shutter order form
2. **Extract** — sends the PDF to Google Gemini AI which returns structured JSON (header + position rows)
3. **Map** — applies the mapping rules (colours, endleiste codes, antrieb codes, bemerkung parsing, etc.)
4. **Display** — shows extracted data as a table, mapped data as a table, full JSON, and TXT preview
5. **Download** — produces a tab-separated `.txt` file with 1 header row + N position rows

---

## Mapping Rules Applied

### Header Row (11 columns)
| Col | Source | Logic |
|-----|--------|-------|
| 1 | Lieferanschrift | Company name |
| 2 | Kamsttoflesster für BV | Order reference |
| 3 | Number beside "Roll" | Document/order number |
| 4 | Liefertermin | Delivery date |
| 5 | Rolladen | Silber→SILBER · Anthrazit→ANTHRAZIT · Weiß→WEISS |
| 6 | Konstruktion type | e.g. Erhöht, Standard |
| 7 | Konstruktion number | e.g. 2750er |
| 8 | Aussenschürze | e.g. 140 mm Hartschaum |
| 9 | Endleiste | *9006→hwf9006 · *7016→hwf7016 · *9016→hwf9016 |
| 10 | Antrieb | IO→IO · SMI→SMI |
| 11 | Gesamt | Total piece count |

### Position Rows (10 columns each)
| Col | Rule |
|-----|------|
| 1 | Running line number |
| 2 | Stück |
| 3 | Breite (mm) |
| 4 | Höhe (mm) |
| 5 | L column: 1 if L, else 0 |
| 6 | R column: 1 if R, else 0 |
| 7 | Elektro + IO header → 1; Elektro + SMI → 2; else 0 |
| 8 | POS label (EG1, DG3…) |
| 9 | Bemerkung: Notkurbel→8 · Rolladenkasten→Rolladenkasten · else 0 |
| 10 | Bemerkung number (e.g. 180mm) else 0 |

---

## Prerequisites

- Docker ≥ 20.x
- A **Google Gemini API key** (get one at https://aistudio.google.com/apikey)

---

## Running with Docker

### Option A — Build locally

```bash
# Clone / navigate to this directory
cd rolladen-app

# Build the image
docker build -t rolladen-extractor .

# Run the container
docker run -p 5000:5000 \
  -e GEMINI_API_KEY=your-gemini-api-key \
  rolladen-extractor
```

Then open **http://localhost:5000** in your browser.

---

### Option B — Docker Compose

```bash
# Create a .env file and add your API key
echo "GEMINI_API_KEY=your-gemini-api-key" > .env

# Start
docker compose up --build

# Stop
docker compose down
```

---

### Option C — Pull pre-built image

```bash
docker pull ghcr.io/your-org/rolladen-extractor:latest

docker run -p 5000:5000 \
  -e GEMINI_API_KEY=your-gemini-api-key \
  ghcr.io/your-org/rolladen-extractor:latest
```

> **Note:** Replace `your-org` with the actual registry namespace once pushed.

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | ✅ Yes | — | Your Google Gemini API key |
| `GEMINI_MODEL` | No | `gemini-2.0-flash` | Gemini model to use |
| `PORT` | No | `5000` | HTTP port inside container |

---

## Local Development (without Docker)

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Create a .env file and add your API key
echo "GEMINI_API_KEY=your-gemini-api-key" > .env

python app.py
```

---

## Project Structure

```
rolladen-app/
├── app.py              # Flask application & routes
├── extractor.py        # Gemini AI PDF extraction
├── mapper.py           # Mapping logic (header + positions)
├── templates/
│   └── index.html      # Single-page frontend
├── requirements.txt
├── .env                # Environment variables (API Key)
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## Output Format

The downloaded `.txt` file is **tab-separated** with:
- **Line 1** — 11 header values
- **Lines 2–N** — 10 position values each (one per position row)

Example:
```
Musterbau & Holztechnik GmbH\tP2026-71881\t0803260522\t15.05.2026\tANTHRAZIT\tErhöht\t2750er\t140 mm Hartschaum\thwf7016\tIO\t13
1\t2\t920\t1450\t0\t1\t1\tEG1\t0\t0
2\t1\t920\t1450\t0\t1\t1\tEG2\t0\t0
...
```
