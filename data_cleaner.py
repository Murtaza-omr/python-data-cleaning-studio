#!/usr/bin/env python3
"""
Python Data Cleaning Studio - CLI
استوديو تنظيف البيانات ببايثون - أداة سطر أوامر

Real CSV profiling + repeatable cleaning pipeline. Python 3 standard library only.
By المبرمج مرتضى / Programmer Mortada

Usage:
    python3 data_cleaner.py input.csv -o cleaned.csv --report report.json \
        --trim --dedupe --drop-empty-rows --fill median \
        --case title --dates-iso --strip-currency --drop-outliers

Notes: currency symbols/codes ($ € £ ¥ IQD USD EUR GBP د.ع), accounting
negatives like (1,234) and ($1,200), and Arabic-Indic digits (٠-٩) are
understood. Exported CSV cells that could be spreadsheet formulas are
prefixed with a single quote (plain numbers such as -5 are left alone).
Standard deviation reported is the population standard deviation.
"""
import argparse
import csv
import io
import json
import math
import re
import statistics
import sys
from collections import Counter
from decimal import Decimal

# === SHARED CORE START (identical in CLI and generated script) ===
MISSING = {"", "null", "none", "nan", "n/a", "na", "-", "?"}
BOOLS = {"true", "false", "yes", "no"}
MONTHS = {}
for _i, (_abbr, _full) in enumerate([
        ("jan", "january"), ("feb", "february"), ("mar", "march"),
        ("apr", "april"), ("may", "may"), ("jun", "june"),
        ("jul", "july"), ("aug", "august"), ("sep", "september"),
        ("oct", "october"), ("nov", "november"), ("dec", "december")]):
    MONTHS[_abbr] = _i + 1
    MONTHS[_full] = _i + 1
MONTHS["sept"] = 9
_DIGIT_MAP = {}
for _i in range(10):
    _DIGIT_MAP[chr(0x660 + _i)] = str(_i)   # Arabic-Indic ٠-٩
    _DIGIT_MAP[chr(0x6F0 + _i)] = str(_i)   # Extended Arabic-Indic ۰-۹
_DIGIT_MAP["٫"] = "."   # Arabic decimal separator
_DIGIT_MAP["٬"] = ","   # Arabic thousands separator
_CURRENCY_TOKEN = r"(?:[$€£¥]|IQD|USD|EUR|GBP|د\.ع\.?)"
_PLAIN_NUMBER_RE = re.compile(r"^[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?$")


def normalize_digits(s):
    return "".join(_DIGIT_MAP.get(ch, ch) for ch in str(s))


def is_missing(v):
    return v is None or str(v).strip().lower() in MISSING


def _numeric_core(s):
    """Validate a numeric core; commas only as strict thousands grouping.
    Return the plain string (commas removed) or None."""
    m = re.match(r"^([+-]?)(\d{1,3}(?:,\d{3})+)(\.\d*)?$", s)
    if m:
        return m[1] + m[2].replace(",", "") + (m[3] or "")
    if _PLAIN_NUMBER_RE.match(s):
        return s
    return None


def _parse_money_or_plain(s):
    """Return (value, plain_string, is_currency_or_grouped) or None.
    Handles +5, $1,200.50, 5000 IQD, د.ع, accounting (1,234) / ($1,200).
    Malformed grouping ($12,34) and non-finite values (1e999) are rejected."""
    s = normalize_digits(str(s).strip())
    if not s:
        return None
    if _PLAIN_NUMBER_RE.match(s):
        value = float(s)
        return (value, s, False) if math.isfinite(value) else None
    accounting = False
    if len(s) > 2 and s.startswith("(") and s.endswith(")"):
        accounting = True
        s = s[1:-1].strip()
        if s[:1] in ("+", "-"):
            return None
    plain = None
    is_money = accounting
    m = re.match(r"^([+-]?)\s*(" + _CURRENCY_TOKEN + r")\s*([+-]?)(.+)$",
                 s, re.IGNORECASE)
    if m:
        if m[1] and m[3]:
            return None
        core = _numeric_core(m[4].strip())
        if core is None or "e" in core.lower():
            return None
        sign = m[1] or m[3]
        if core[:1] in ("+", "-"):
            if sign:
                return None
            plain = core
        else:
            plain = sign + core
        is_money = True
    else:
        m = re.match(r"^(.+?)\s*(" + _CURRENCY_TOKEN + r")$", s, re.IGNORECASE)
        if m:
            core = _numeric_core(m[1].strip())
            if core is None or "e" in core.lower():
                return None
            plain = core
            is_money = True
        else:
            plain = _numeric_core(s)
            if plain is None:
                return None
            is_money = is_money or ("," in s)
    try:
        value = float(plain)
    except (ValueError, OverflowError):
        return None
    if not math.isfinite(value):
        return None
    if accounting:
        value = -abs(value)
        plain = plain.lstrip("+-")
        plain = ("-" + plain) if value != 0 else plain
    return value, plain, is_money


def parse_number(v):
    """Return float for numeric / currency / thousands-separated cells, else None."""
    parsed = _parse_money_or_plain(v)
    return parsed[0] if parsed else None


def strip_currency_value(v):
    """Plain-number string for currency/grouped/accounting cells, else None."""
    parsed = _parse_money_or_plain(v)
    if parsed and parsed[2]:
        return parsed[1]
    return None


def _valid_ymd(y, mo, d):
    if not (1 <= mo <= 12):
        return False
    leap = (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
    days = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return 1 <= d <= days[mo - 1]


def parse_date(v, slash_order=None):
    """Parse common date formats -> 'YYYY-MM-DD' (zero-padded) or None.
    Slash dates: slash_order 'DMY'/'MDY' when inferred per column; otherwise
    a part > 12 decides, ambiguous defaults to DD/MM/YYYY. A timestamp suffix
    must be a valid time (optional Z/offset); month names must match exactly."""
    s = normalize_digits(str(v).strip())
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ](\d{2}):(\d{2})"
                 r"(?::(\d{2})(?:\.\d+)?)?\s*"
                 r"(Z|[+-]\d{2}(?::?\d{2})?)?)?$", s)
    if m:
        y, mo, d = int(m[1]), int(m[2]), int(m[3])
        if m[4] is not None:
            hh, mm = int(m[4]), int(m[5])
            ss = int(m[6]) if m[6] else 0
            if hh > 23 or mm > 59 or ss > 59:
                return None
            off = m[7]
            if off and off != "Z":
                digits = off[1:].replace(":", "")
                if int(digits[:2]) > 23 or (len(digits) > 2 and int(digits[2:]) > 59):
                    return None
    else:
        m = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$", s)
        if m:
            a, b, y = int(m[1]), int(m[2]), int(m[3])
            if slash_order == "DMY":
                d, mo = a, b
            elif slash_order == "MDY":
                mo, d = a, b
            elif a > 12:
                d, mo = a, b
            elif b > 12:
                mo, d = a, b
            else:
                d, mo = a, b  # DD/MM/YYYY default
        else:
            m = re.match(r"^([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})$", s)
            if m and m[1].lower() in MONTHS:
                mo, d, y = MONTHS[m[1].lower()], int(m[2]), int(m[3])
            else:
                m = re.match(r"^(\d{1,2})\s+([A-Za-z]+)\.?,?\s+(\d{4})$", s)
                if m and m[2].lower() in MONTHS:
                    d, mo, y = int(m[1]), MONTHS[m[2].lower()], int(m[3])
                else:
                    return None
    if not _valid_ymd(y, mo, d):
        return None
    return "%04d-%02d-%02d" % (y, mo, d)


def cell_kind(v):
    s = normalize_digits(str(v).strip())
    if s.lower() in BOOLS:
        return "boolean"
    if re.match(r"^[+-]?\d+$", s) and parse_number(s) is not None:
        return "integer"
    # fast path: only attempt numeric/date parsing when the shape can match
    if s and (s[0].isdigit() or s[0] in "+-($€£¥"
              or re.match(r"(?i)(IQD|USD|EUR|GBP|د\.ع)", s)):
        if parse_number(s) is not None:
            return "float"
    if any(ch.isdigit() for ch in s) and ("-" in s or "/" in s or " " in s):
        if parse_date(s):
            return "date"
    return "text"


def infer_type(values):
    """Infer column type (structured type wins at >=80% of non-missing cells)
    and consistency = dominant-type share of non-missing cells, where
    integers count as matching a float-dominant column. Pure text = 1.0."""
    vals = [v for v in values if not is_missing(v)]
    if not vals:
        return "text", 0.0
    kinds = Counter(cell_kind(v) for v in vals)
    n = len(vals)
    share = {k: kinds[k] / n for k in ("boolean", "date", "integer", "text")}
    share["float"] = (kinds["integer"] + kinds["float"]) / n
    consistency = max(share.values())
    for t in ("boolean", "date", "integer", "float"):
        if share[t] >= 0.8:
            return t, consistency
    return "text", consistency


def numeric_values(values):
    out = []
    for v in values:
        if not is_missing(v):
            num = parse_number(v)
            if num is not None:
                out.append(num)
    return out


def iqr_bounds(nums):
    if len(nums) < 4:
        return None
    s = sorted(nums)

    def q(p):
        pos = (len(s) - 1) * p
        lo, hi = math.floor(pos), math.ceil(pos)
        return s[lo] if lo == hi else s[lo] + (s[hi] - s[lo]) * (pos - lo)

    q1, q3 = q(0.25), q(0.75)
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr


def round_half_up(x, digits):
    factor = 10 ** digits
    return math.floor(x * factor + 0.5) / factor


def format_median(x):
    """Median fill formatting identical to the web UI: round to 6 decimals
    (half-up), plain decimal notation (1234567.5 stays 1234567.5)."""
    r = math.floor(x * 1e6 + 0.5) / 1e6
    if r == 0:
        return "0"
    if abs(r) >= 1e21:
        return repr(r)
    return format(Decimal(repr(r)).normalize(), "f")


def title_case(s):
    """One shared algorithm: lowercase everything, then capitalize the first
    letter of each word (words separated by space or hyphen only)."""
    lowered = str(s).lower()
    parts = re.split(r"([ \-])", lowered)
    out = []
    for part in parts:
        if part in (" ", "-") or part == "":
            out.append(part)
            continue
        chars = list(part)
        for i, ch in enumerate(chars):
            if ch.isalpha():
                chars[i] = ch.upper()
                break
        out.append("".join(chars))
    return "".join(out)


def mode_value(values):
    counts = {}
    order = []
    for v in values:
        if v not in counts:
            counts[v] = 0
            order.append(v)
        counts[v] += 1
    best, best_n = "", -1
    for v in order:
        if counts[v] > best_n:
            best, best_n = v, counts[v]
    return best


def top_values(values, limit=5):
    counts = {}
    order = []
    for v in values:
        if v not in counts:
            counts[v] = 0
            order.append(v)
        counts[v] += 1
    first_seen = {v: i for i, v in enumerate(order)}
    ranked = sorted(order, key=lambda v: (-counts[v], first_seen[v]))
    return [{"value": v, "count": counts[v]} for v in ranked[:limit]]


def profile(headers, rows):
    cols = []
    total_missing = 0
    total_outliers = 0
    numeric_cells = 0
    non_missing_cells = 0
    consistency = []
    for j, h in enumerate(headers):
        values = [r[j] for r in rows]
        missing = sum(1 for v in values if is_missing(v))
        total_missing += missing
        non_missing_cells += len(values) - missing
        ctype, consist = infer_type(values)
        if len(values) - missing > 0:
            consistency.append(consist)
        col = {
            "name": h, "type": ctype,
            "missing": missing,
            "missing_pct": round_half_up(100 * missing / len(rows), 2) if rows else 0,
            "unique": len({str(v).strip() for v in values if not is_missing(v)}),
        }
        if ctype in ("integer", "float"):
            nums = numeric_values(values)
            numeric_cells += len(nums)
            bounds = iqr_bounds(nums)
            outliers = sum(1 for x in nums if bounds and (x < bounds[0] or x > bounds[1]))
            total_outliers += outliers
            if nums:
                col.update({
                    "min": min(nums), "max": max(nums),
                    "mean": round_half_up(statistics.fmean(nums), 4),
                    "median": statistics.median(nums),
                    # population standard deviation
                    "std": round_half_up(statistics.pstdev(nums), 4) if len(nums) > 1 else 0,
                    "outliers": outliers,
                })
        else:
            col["top_values"] = top_values(
                [str(v).strip() for v in values if not is_missing(v)])
        cols.append(col)
    seen, dupes = set(), 0
    for r in rows:
        key = tuple(r)
        if key in seen:
            dupes += 1
        seen.add(key)
    cells = len(rows) * len(headers)
    missing_ratio = total_missing / cells if cells else 0
    dup_ratio = dupes / len(rows) if rows else 0
    outlier_ratio = min(1.0, total_outliers / numeric_cells) if numeric_cells else 0
    consist_score = statistics.fmean(consistency) if consistency else 0
    # Quality score (0-100): completeness 40 + uniqueness 25 + outliers 20
    # + type consistency 15 (dominant-type share per column, averaged).
    if not rows or non_missing_cells == 0:
        quality = 0
    else:
        quality = round_half_up(
            40 * (1 - missing_ratio) + 25 * (1 - dup_ratio)
            + 20 * (1 - outlier_ratio) + 15 * consist_score, 1)
    return {
        "rows": len(rows), "columns": len(headers),
        "missing_cells": total_missing,
        "missing_pct": round_half_up(100 * missing_ratio, 2),
        "duplicate_rows": dupes, "outlier_cells": total_outliers,
        "quality_score": quality, "column_profiles": cols,
    }


def _slash_order(values):
    """Infer slash-date order for a column: a first part > 12 proves DD/MM,
    a second part > 12 proves MM/DD; ambiguous-only defaults to DD/MM."""
    proof = None
    for v in values:
        if is_missing(v):
            continue
        m = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$",
                     normalize_digits(str(v).strip()))
        if not m:
            continue
        a, b = int(m[1]), int(m[2])
        found = "DMY" if a > 12 >= b else ("MDY" if b > 12 >= a else None)
        if found:
            if proof and proof != found:
                return None  # conflicting proofs: decide per cell
            proof = found
    return proof or "DMY"


def clean_rows(headers, rows, opts):
    """Apply the selected pipeline steps in fixed order; return (rows, effects).
    opts keys: trim, drop_empty_rows, strip_currency, dates_iso, case, fill,
    dedupe, drop_outliers."""
    rows = [list(r) for r in rows]
    effects = []

    if opts.get("trim"):
        n = 0
        for r in rows:
            for j, v in enumerate(r):
                if v != v.strip():
                    r[j] = v.strip()
                    n += 1
        effects.append({"step": "trim", "cells_changed": n})

    if opts.get("drop_empty_rows"):
        before = len(rows)
        rows = [r for r in rows if any(not is_missing(v) for v in r)]
        effects.append({"step": "drop_empty_rows", "rows_removed": before - len(rows)})

    if opts.get("strip_currency"):
        n = 0
        for r in rows:
            for j, v in enumerate(r):
                plain = strip_currency_value(v)
                if plain is not None and plain != v:
                    r[j] = plain
                    n += 1
        effects.append({"step": "strip_currency", "cells_changed": n})

    if opts.get("dates_iso"):
        n = 0
        for j in range(len(headers)):
            values = [r[j] for r in rows]
            ctype, _ = infer_type(values)
            if ctype != "date":
                continue
            order = _slash_order(values)
            for r in rows:
                iso = parse_date(r[j], order) if not is_missing(r[j]) else None
                if iso and iso != r[j].strip():
                    r[j] = iso
                    n += 1
        effects.append({"step": "dates_iso", "cells_changed": n})

    if opts.get("case", "none") != "none":
        n = 0
        fn = {"lower": str.lower, "upper": str.upper,
              "title": title_case}[opts["case"]]
        for r in rows:
            for j, v in enumerate(r):
                if any(ch.isalpha() for ch in v) and cell_kind(v) == "text":
                    new = fn(v)
                    if new != v:
                        r[j] = new
                        n += 1
        effects.append({"step": "case_" + opts["case"], "cells_changed": n})

    if opts.get("fill", "none") != "none":
        if opts["fill"] == "drop":
            before = len(rows)
            rows = [r for r in rows if all(not is_missing(v) for v in r)]
            effects.append({"step": "fill_drop_rows",
                            "rows_removed": before - len(rows)})
        else:
            n = 0
            for j in range(len(headers)):
                values = [r[j] for r in rows]
                present = [str(v).strip() for v in values if not is_missing(v)]
                if not present:
                    continue  # all-missing column: fills nothing, counts 0
                ctype, _ = infer_type(values)
                if opts["fill"] == "zero":
                    fill = "0"
                elif opts["fill"] == "median" and ctype in ("integer", "float"):
                    nums = numeric_values(values)
                    fill = format_median(statistics.median(nums)) if nums \
                        else mode_value(present)
                else:  # mode (and median fallback for non-numeric)
                    fill = mode_value(present)
                for r in rows:
                    if is_missing(r[j]):
                        r[j] = fill
                        n += 1
            effects.append({"step": "fill_" + opts["fill"], "cells_changed": n})

    if opts.get("dedupe"):
        seen, kept = set(), []
        for r in rows:
            key = tuple(r)
            if key not in seen:
                seen.add(key)
                kept.append(r)
        effects.append({"step": "dedupe", "rows_removed": len(rows) - len(kept)})
        rows = kept

    if opts.get("drop_outliers"):
        bounds = {}
        for j in range(len(headers)):
            ctype, _ = infer_type([r[j] for r in rows])
            if ctype in ("integer", "float"):
                b = iqr_bounds(numeric_values([r[j] for r in rows]))
                if b:
                    bounds[j] = b
        kept = []
        for r in rows:
            bad = False
            for j, (lo, hi) in bounds.items():
                num = parse_number(r[j]) if not is_missing(r[j]) else None
                if num is not None and (num < lo or num > hi):
                    bad = True
                    break
            if not bad:
                kept.append(r)
        effects.append({"step": "drop_outliers",
                        "rows_removed": len(rows) - len(kept)})
        rows = kept

    return rows, effects


def _logical_lines(text, limit=20):
    """First (limit) non-empty lines, respecting quoted newlines."""
    lines, cur, in_q = [], [], False
    i = 0
    while i < len(text) and len(lines) < limit:
        ch = text[i]
        if ch == '"':
            if in_q and i + 1 < len(text) and text[i + 1] == '"':
                cur.append('""')
                i += 2
                continue
            in_q = not in_q
            cur.append(ch)
        elif ch == "\n" and not in_q:
            line = "".join(cur).rstrip("\r")
            if line.strip():
                lines.append(line)
            cur = []
        else:
            cur.append(ch)
        i += 1
    if len(lines) < limit:
        line = "".join(cur).rstrip("\r")
        if line.strip():
            lines.append(line)
    return lines


def detect_delimiter(text):
    """Score each candidate by per-line consistency: the modal field count
    per line (outside quotes) and how many of the first 20 lines match it."""
    lines = _logical_lines(text, 20)
    if not lines:
        return ","
    best, best_score = ",", None
    for order, d in enumerate((",", ";", "\t")):
        counts = []
        for line in lines:
            in_q, fields, i = False, 1, 0
            while i < len(line):
                ch = line[i]
                if ch == '"':
                    if in_q and i + 1 < len(line) and line[i + 1] == '"':
                        i += 1
                    else:
                        in_q = not in_q
                elif ch == d and not in_q:
                    fields += 1
                i += 1
            counts.append(fields)
        freq = Counter(counts)
        modal = max(freq, key=lambda c: (freq[c], c))
        consistency = freq[modal] / len(lines)
        score = (1 if modal > 1 else 0, consistency, modal, -order)
        if best_score is None or score > best_score:
            best, best_score = d, score
    return best


def has_unclosed_quote(text, delim):
    in_q, field_start, i = False, True, 0
    while i < len(text):
        ch = text[i]
        if in_q:
            if ch == '"':
                if i + 1 < len(text) and text[i + 1] == '"':
                    i += 1
                else:
                    in_q = False
        elif ch == '"' and field_start:
            in_q, field_start = True, False
        elif ch == delim or ch in "\r\n":
            field_start = True
        else:
            field_start = False
        i += 1
    return in_q


def dedupe_headers(headers):
    """Rename duplicate headers name_2, name_3, ... ; return (headers, renames)."""
    used, out, renames = set(), [], []
    for h in headers:
        if h not in used:
            used.add(h)
            out.append(h)
            continue
        k = 2
        while "%s_%d" % (h, k) in used:
            k += 1
        new = "%s_%d" % (h, k)
        used.add(new)
        out.append(new)
        renames.append((h, new))
    return out, renames


def parse_input(text, no_header=False):
    """Parse CSV text -> dict(headers, rows, delimiter, ragged, warnings,
    renamed_headers). Raises ValueError on effectively-empty input."""
    if text is None or not str(text).strip():
        raise ValueError("empty input")
    text = str(text).lstrip("\ufeff")
    delim = detect_delimiter(text)
    raw = list(csv.reader(io.StringIO(text), delimiter=delim))
    while raw and all(str(c).strip() == "" for c in raw[-1]):
        raw.pop()  # trailing blank rows
    if not raw:
        raise ValueError("empty input")
    warnings = []
    if has_unclosed_quote(text, delim):
        warnings.append("unclosed_quote")
    if no_header:
        width = 0
        for r in raw:
            width = max(width, len(r))
        headers = ["column_%d" % (i + 1) for i in range(width)]
        data, renamed = raw, []
    else:
        headers = [str(h).strip() or "column_%d" % (i + 1)
                   for i, h in enumerate(raw[0])]
        headers, renamed = dedupe_headers(headers)
        data = raw[1:]
    ragged = sum(1 for r in data if len(r) != len(headers))
    rows = [(list(r) + [""] * len(headers))[:len(headers)] for r in data]
    return {"headers": headers, "rows": rows, "delimiter": delim,
            "ragged": ragged, "warnings": warnings,
            "renamed_headers": renamed}


def safe_export_cell(v):
    """Neutralize spreadsheet formula injection: prefix ' to cells starting
    with = + - @ (after optional leading tab/CR), unless a plain number."""
    s = "" if v is None else str(v)
    stripped = s.lstrip("\t\r")
    if stripped[:1] in ("=", "+", "-", "@") and not _PLAIN_NUMBER_RE.match(s.strip()):
        return "'" + s
    return s


def write_csv(path, headers, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([safe_export_cell(h) for h in headers])
        for r in rows:
            w.writerow([safe_export_cell(c) for c in r])
# === SHARED CORE END ===


def _read_input(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return f.read()


def main(argv=None):
    p = argparse.ArgumentParser(description="Python Data Cleaning Studio CLI — المبرمج مرتضى / Programmer Mortada")
    p.add_argument("input", help="input CSV file")
    p.add_argument("-o", "--output", default="cleaned.csv", help="cleaned CSV output (default cleaned.csv)")
    p.add_argument("--report", help="write JSON quality report (before/after) to this path")
    p.add_argument("--trim", action="store_true", help="trim whitespace in every cell")
    p.add_argument("--dedupe", action="store_true", help="drop duplicate rows")
    p.add_argument("--drop-empty-rows", action="store_true", help="drop fully empty rows")
    p.add_argument("--fill", choices=["median", "mode", "zero", "drop", "none"], default="none",
                   help="fill missing: median (numeric) + mode (text), mode, zero, or drop rows")
    p.add_argument("--case", choices=["lower", "upper", "title", "none"], default="none",
                   help="normalize text case")
    p.add_argument("--dates-iso", action="store_true", help="convert date columns to YYYY-MM-DD")
    p.add_argument("--strip-currency", action="store_true",
                   help="strip currency symbols/codes and thousands separators")
    p.add_argument("--drop-outliers", action="store_true",
                   help="drop rows with numeric outliers (IQR rule)")
    p.add_argument("--no-header", action="store_true", help="first row is data, not a header")
    opts = p.parse_args(argv)

    try:
        text = _read_input(opts.input)
    except UnicodeDecodeError:
        print("Error: %s is not valid UTF-8 text." % opts.input, file=sys.stderr)
        return 1
    except OSError as e:
        print("Error: cannot read %s: %s" % (opts.input, e), file=sys.stderr)
        return 1
    try:
        parsed = parse_input(text, no_header=opts.no_header)
    except ValueError:
        print("Error: input file is empty (no data rows or header).", file=sys.stderr)
        return 1
    except csv.Error as e:
        print("Error: could not parse %s as CSV: %s" % (opts.input, e), file=sys.stderr)
        return 1
    headers, rows = parsed["headers"], parsed["rows"]
    delim, ragged = parsed["delimiter"], parsed["ragged"]

    clean_opts = {"trim": opts.trim, "drop_empty_rows": opts.drop_empty_rows,
                  "strip_currency": opts.strip_currency, "dates_iso": opts.dates_iso,
                  "case": opts.case, "fill": opts.fill, "dedupe": opts.dedupe,
                  "drop_outliers": opts.drop_outliers}
    before = profile(headers, rows)
    cleaned, effects = clean_rows(headers, rows, clean_opts)
    after = profile(headers, cleaned)

    try:
        write_csv(opts.output, headers, cleaned)
    except OSError as e:
        print("Error: cannot write output %s: %s" % (opts.output, e), file=sys.stderr)
        return 1
    if opts.report:
        report = {"tool": "Python Data Cleaning Studio",
                  "credit": "المبرمج مرتضى / Programmer Mortada",
                  "delimiter": delim, "ragged_rows": ragged,
                  "warnings": parsed["warnings"],
                  "renamed_headers": [list(r) for r in parsed["renamed_headers"]],
                  "steps": effects, "before": before, "after": after}
        try:
            with open(opts.report, "w", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
        except OSError as e:
            print("Error: cannot write report %s: %s" % (opts.report, e),
                  file=sys.stderr)
            print("Note: cleaned CSV was written to %s, but the run did not "
                  "fully succeed." % opts.output, file=sys.stderr)
            return 1

    print("=== Python Data Cleaning Studio ===")
    print("Delimiter detected: %r | ragged rows padded/truncated: %d" % (delim, ragged))
    if "unclosed_quote" in parsed["warnings"]:
        print("Warning: input contains an unclosed quote; the last field may "
              "have swallowed following lines.")
    for old, new in parsed["renamed_headers"]:
        print("Note: duplicate header %r renamed to %r." % (old, new))
    if len(rows) > 50000:
        print("Note: large file (%d rows) — processing may take a while." % len(rows))
    print("Before: %d rows x %d cols | missing %s%% | duplicates %d | "
          "outliers %d | quality %s/100" % (
              before["rows"], before["columns"], before["missing_pct"],
              before["duplicate_rows"], before["outlier_cells"],
              before["quality_score"]))
    for c in before["column_profiles"]:
        extra = ("mean=%s median=%s min=%s max=%s std(population)=%s" % (
            c["mean"], c["median"], c["min"], c["max"], c["std"])
            if "mean" in c else "top=" + ", ".join(
                "%s(%d)" % (t["value"], t["count"]) for t in c.get("top_values", [])))
        print("  - %s: %s, missing %d (%s%%), unique %d, %s" % (
            c["name"], c["type"], c["missing"], c["missing_pct"],
            c["unique"], extra))
    for e in effects:
        n = e.get("rows_removed", e.get("cells_changed", 0))
        print("Step %s: %d %s" % (
            e["step"], n,
            "rows removed" if "rows_removed" in e else "cells changed"))
    print("After:  %d rows | missing %s%% | duplicates %d | outliers %d | "
          "quality %s/100" % (after["rows"], after["missing_pct"],
                              after["duplicate_rows"], after["outlier_cells"],
                              after["quality_score"]))
    print("Cleaned CSV written to %s" % opts.output)
    if opts.report:
        print("JSON report written to %s" % opts.report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
