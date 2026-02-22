from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd


@dataclass
class ParsedContext:
    nam_hoc: str
    hoc_ky: str


def clean_str(value: object) -> str | None:
    if pd.isna(value) or str(value).strip() == "":
        return None
    text = str(value).strip()
    if text.endswith(".0") and len(text) > 2:
        return text[:-2]
    return text


def detect_context(df: pd.DataFrame) -> ParsedContext | None:
    content = df.head(20).to_string()
    year_match = re.search(r"(\d{4})\s*-\s*(\d{4})", content)
    if not year_match:
        return None
    nam_hoc = f"{year_match.group(1)}-{year_match.group(2)}"
    normalized = content.lower()
    if "học kỳ 1" in normalized or "hoc ky 1" in normalized:
        hoc_ky = "HK1"
    elif "học kỳ 2" in normalized or "hoc ky 2" in normalized:
        hoc_ky = "HK2"
    else:
        hoc_ky = "CaNam"
    return ParsedContext(nam_hoc=nam_hoc, hoc_ky=hoc_ky)


def calculate_grade(student_nien_khoa: str, file_nam_hoc: str) -> int:
    try:
        student_start = int(student_nien_khoa.split("-")[0])
        file_start = int(file_nam_hoc.split("-")[0])
    except (ValueError, AttributeError, IndexError):
        return 0
    delta = file_start - student_start
    return 10 + delta if 0 <= delta <= 2 else 0


def find_header(df: pd.DataFrame, from_row: int) -> tuple[int, int]:
    row_count, col_count = df.shape
    for r in range(from_row + 1, min(from_row + 10, row_count)):
        for c in range(col_count):
            text = str(df.iat[r, c]).lower()
            if "môn" in text and "học" in text:
                return r, c
    return -1, -1


def map_score_columns(df: pd.DataFrame, header_row: int, hoc_ky: str) -> dict[str, int]:
    col_count = df.shape[1]
    mapping = {"tx": -1, "gk": -1, "ck": -1, "tb": -1}
    for c in range(col_count):
        text = str(df.iat[header_row, c]).lower().strip()
        if hoc_ky == "CaNam":
            if "cả năm" in text or text in {"tb", "tbm"}:
                mapping["tb"] = c
            continue
        if "tx" in text:
            mapping["tx"] = c
        elif "gk" in text:
            mapping["gk"] = c
        elif "ck" in text:
            mapping["ck"] = c
        elif text == "tb" or "tbm" in text:
            mapping["tb"] = c
    return mapping


def extract_assessment(df: pd.DataFrame, start_row: int) -> dict[str, str | None]:
    row_count, col_count = df.shape
    output = {"kq_hoc_tap": None, "kq_ren_luyen": None, "danh_hieu": None, "nhan_xet": None}
    for r in range(start_row, min(start_row + 20, row_count)):
        row_text = " | ".join([str(df.iat[r, c]) for c in range(col_count) if pd.notna(df.iat[r, c])])
        if "KQHT" in row_text or "Học lực" in row_text:
            for part in row_text.split("|"):
                if "KQHT" in part or "Học lực" in part:
                    output["kq_hoc_tap"] = part.split(":")[-1].strip()
                if "KQRL" in part or "Hạnh kiểm" in part:
                    output["kq_ren_luyen"] = part.split(":")[-1].strip()
                if "Danh hiệu" in part:
                    output["danh_hieu"] = part.split(":")[-1].strip()
        if "Nhận xét" in row_text:
            output["nhan_xet"] = row_text.split(":")[-1].strip()
    return output
