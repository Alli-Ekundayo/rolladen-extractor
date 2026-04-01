import re
import logging

logger = logging.getLogger(__name__)

# ─── HEADER MAPPING ──────────────────────────────────────────────────────────

def map_color(rolladen: str) -> str:
    """COL 5: Map Rolladen colour string."""
    val = rolladen.lower()
    if 'silber' in val:
        return 'SILBER'
    elif 'anthrazit' in val:
        return 'ANTHRAZIT'
    elif 'wei' in val:          # Weiß / Weiss / weiss
        return 'WEISS'
    return rolladen             # fallback: keep original


def map_endleiste(endleiste: str) -> str:
    """COL 9: Map Endleiste suffix to hwf code."""
    val = endleiste.strip()
    if val.endswith('9006'):
        return 'hwf9006'
    elif val.endswith('7016'):
        return 'hwf7016'
    elif val.endswith('9016'):
        return 'hwf9016'
    return val                  # fallback


def map_antrieb_header(antrieb: str) -> str:
    """COL 10: Map Antrieb header value."""
    val = antrieb.upper()
    if 'SMI' in val:
        return 'SMI'
    elif 'IO' in val:
        return 'IO'
    return antrieb              # fallback


def map_header(header: dict) -> dict:
    """Apply all header mapping rules and return ordered dict."""
    return {
        'col01_lieferanschrift':     header.get('lieferanschrift', ''),
        'col02_kamsttoflesster_bv':  header.get('kamsttoflesster_bv', ''),
        'col03_order_number':        str(header.get('order_number', '')),
        'col04_liefertermin':        header.get('liefertermin', ''),
        'col05_rolladen':            map_color(header.get('rolladen', '')),
        'col06_konstruktion_type':   header.get('konstruktion_type', ''),
        'col07_konstruktion_number': header.get('konstruktion_number', ''),
        'col08_aussenschuerze':      header.get('aussenschuerze', ''),
        'col09_endleiste':           map_endleiste(header.get('endleiste', '')),
        'col10_antrieb':             map_antrieb_header(header.get('antrieb', '')),
        'col11_stueck_total':        str(header.get('stueck_total', 0)),
    }


# ─── POSITION MAPPING ────────────────────────────────────────────────────────

def map_antrieb_position(antrieb_cell: str, antrieb_header: str) -> str:
    """
    COL 7: Map position Antrieb value.
    Elektro + IO header → "1"
    Elektro + SMI header → "2"
    else → "0"
    """
    cell_upper = antrieb_cell.upper()
    hdr_upper  = antrieb_header.upper()

    if 'ELEKTRO' in cell_upper or 'EELKTRO' in cell_upper:   # handle typos
        if 'IO' in hdr_upper:
            return '1'
        elif 'SMI' in hdr_upper:
            return '2'
    return '0'


def parse_bemerkung(bemerkung: str):
    """
    COL 9 + COL 10: Parse Bemerkung field.
    Returns (bem_code, bem_number)
    Notkurbel          → ('8', '0')
    *Rolladenkasten*   → ('Rolladenkasten', '<number>mm')
    else               → ('0', '0')
    """
    if not bemerkung:
        return '0', '0'

    if 'Notkurbel' in bemerkung:
        return '8', '0'

    if 'Rolladenkasten' in bemerkung or 'Rolladenkasten' in bemerkung:
        nums = re.findall(r'\d+', bemerkung)
        number = nums[0] + 'mm' if nums else '0'
        return 'Rolladenkasten', number

    return '0', '0'


def map_positions(positions: list, antrieb_header: str) -> list:
    """Apply all position mapping rules."""
    mapped = []
    for line_num, pos in enumerate(positions, start=1):
        bem_code, bem_number = parse_bemerkung(pos.get('bemerkung', ''))

        mapped.append({
            'col01_line':      str(line_num),
            'col02_stueck':    str(pos.get('stueck', 1)),
            'col03_breite':    str(pos.get('breite', 0)),
            'col04_hoehe':     str(pos.get('hoehe', 0)),
            'col05_l':         '1' if pos.get('l', '').strip().upper() == 'L' else '0',
            'col06_r':         '1' if pos.get('r', '').strip().upper() == 'R' else '0',
            'col07_antrieb':   map_antrieb_position(pos.get('antrieb', ''), antrieb_header),
            'col08_pos':       pos.get('pos', ''),
            'col09_bemerkung': bem_code,
            'col10_bem_number': bem_number,
        })
    return mapped


# ─── TOP-LEVEL MAPPER ────────────────────────────────────────────────────────

def map_data(extracted: dict) -> dict:
    """Full pipeline: map header + all positions."""
    raw_header   = extracted.get('header', {})
    raw_antrieb  = raw_header.get('antrieb', '')

    mapped_header    = map_header(raw_header)
    mapped_positions = map_positions(extracted.get('positions', []), raw_antrieb)

    return {
        'header':    mapped_header,
        'positions': mapped_positions,
    }


# ─── TXT FORMATTER ───────────────────────────────────────────────────────────

def format_txt(mapped: dict) -> str:
    """
    Produce the final TXT output:
      Line 1  → header values (tab-separated)
      Lines 2+ → position values (tab-separated)
    """
    lines = []

    # Header row
    header_values = list(mapped['header'].values())
    lines.append('\t'.join(str(v) for v in header_values))

    # Position rows
    for pos in mapped['positions']:
        pos_values = list(pos.values())
        lines.append('\t'.join(str(v) for v in pos_values))

    return '\n'.join(lines)
