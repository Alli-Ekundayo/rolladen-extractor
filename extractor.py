import base64
import json
import logging
import os
import google.generativeai as genai

logger = logging.getLogger(__name__)

EXTRACTION_PROMPT = """You are a precise data extraction engine. Extract ALL data from this German roller shutter order form (Bestellung für Rolladen).

Return ONLY a valid JSON object with NO markdown, NO explanation, NO backticks — raw JSON only.

Required JSON structure:
{
  "header": {
    "lieferanschrift": "<company name from Lieferanschrift section>",
    "kamsttoflesster_bv": "<value after 'Kamsttoflesster für BV:' or 'Kamsttoflesster für BV'>",
    "order_number": "<the number printed to the right of the large bold 'Roll' heading>",
    "liefertermin": "<date after Liefertermin, format DD.MM.YYYY>",
    "rolladen": "<value after 'Rolladen:'>",
    "konstruktion_type": "<type word e.g. Erhöht or Standard from the Konstruktion field>",
    "konstruktion_number": "<number in parentheses e.g. 2750er or 2500er>",
    "aussenschuerze": "<value on the Aussenschürze line e.g. 140 mm Hartschaum>",
    "endleiste": "<value after 'Endleiste:'>",
    "antrieb": "<full value after 'Antrieb:'>",
    "stueck_total": <integer total from 'Gesamt' field at bottom>
  },
  "positions": [
    {
      "pos": "<position label e.g. EG1, DG3>",
      "breite": <integer width in mm>,
      "hoehe": <integer height in mm>,
      "l": "<'L' if L column has L, else ''>",
      "r": "<'R' if R column has R, else ''>",
      "antrieb": "<value in Antrieb column e.g. Elektro>",
      "bemerkung": "<full text in Bemerkung column, empty string if none>",
      "stueck": <integer quantity>
    }
  ]
}

IMPORTANT EXTRACTION RULES:
- Extract EVERY position row from ALL sections (EG, OG, DG)
- The Breite column may have an extra number before it (e.g. "7 2510") — use only the main width (2510)
- If a position has no Bemerkung, set it to ""
- The order_number is a large number like 0803260522 shown to the right of "Roll"
- kamsttoflesster_bv is in a highlighted yellow box (e.g. P2026-71881)
- Preserve exact spelling of all text values
- For L and R columns: only include "L" or "R" if that letter actually appears in that cell
- stueck_total must match the "Gesamt" number at the bottom of the document
"""


def extract_from_pdf(filepath: str) -> dict:
    """Extract structured data from a PDF using Google Gemini AI."""
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable not set")

    with open(filepath, 'rb') as f:
        pdf_data = f.read()

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash'))

    logger.info("Sending PDF to Gemini for extraction...")
    response = model.generate_content([
        {
            "mime_type": "application/pdf",
            "data": pdf_data
        },
        EXTRACTION_PROMPT
    ])

    raw_text = response.text.strip()
    logger.info(f"Raw Gemini response length: {len(raw_text)}")

    # Clean markdown fences if present
    if raw_text.startswith('```'):
        lines = raw_text.split('\n')
        raw_text = '\n'.join(lines[1:-1]) if lines[-1] == '```' else '\n'.join(lines[1:])
    raw_text = raw_text.strip()

    try:
        extracted = json.loads(raw_text)
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}\nRaw text: {raw_text[:500]}")
        raise ValueError(f"Failed to parse Gemini response as JSON: {e}")

    logger.info(f"Extracted {len(extracted.get('positions', []))} positions")
    return extracted
