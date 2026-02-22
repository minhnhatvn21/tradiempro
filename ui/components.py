from __future__ import annotations

from typing import Any

import streamlit as st


def inject_global_styles() -> None:
    st.markdown(
        """
        <style>
        .block-container {padding-top: 1.2rem; padding-bottom: 1.5rem; max-width: 1200px;}
        .hero {background: linear-gradient(135deg, #0b8f6a, #1263c2); color: white; border-radius: 16px; padding: 20px; margin-bottom: 16px;}
        .glass {background: #ffffff; border: 1px solid #dbe8ff; border-radius: 14px; padding: 14px; box-shadow: 0 8px 24px rgba(16, 65, 124, .08);}
        .small-badge {padding: 6px 10px; border-radius: 999px; font-size: 12px; display: inline-block; margin-top: 4px;}
        .table-wrap {overflow-x:auto; border:1px solid #ddedf8; border-radius:10px; background:#fff;}
        .mobile-note {font-size: 13px; color: #49627b;}
        @media (max-width: 768px) {
            .hero {padding: 16px; border-radius: 12px;}
            .block-container {padding-left: .8rem; padding-right: .8rem;}
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_scores_table(scores: list[dict[str, Any]], loai_ky: str) -> None:
    if loai_ky == "CaNam":
        headers = ["Môn học", "TB cả năm"]
    else:
        headers = ["Môn học", "ĐĐG TX", "ĐĐG GK", "ĐĐG CK", "TB môn"]

    rows_html = ""
    for item in scores:
        mon = item.get("mon_hoc", "-")
        if loai_ky == "CaNam":
            rows_html += f"<tr><td>{mon}</td><td>{item.get('dtb_mon') or '-'}</td></tr>"
            continue
        rows_html += (
            f"<tr><td>{mon}</td><td>{item.get('ddg_tx') or ''}</td><td>{item.get('ddg_gk') or ''}</td>"
            f"<td>{item.get('ddg_ck') or ''}</td><td><b>{item.get('dtb_mon') or ''}</b></td></tr>"
        )

    html = f"""
    <div class='table-wrap'>
      <table style='width:100%; border-collapse:collapse; min-width: 720px;'>
        <thead><tr>{''.join(f'<th style="padding:8px;border:1px solid #ddedf8;background:#eef6ff">{h}</th>' for h in headers)}</tr></thead>
        <tbody>{rows_html}</tbody>
      </table>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_assessment_card(assessment: dict[str, Any]) -> None:
    st.markdown(
        f"""
        <div class='glass'>
          <h4 style='margin:0'>📝 Đánh giá cuối năm</h4>
          <p><b>Học lực:</b> {assessment.get('kq_hoc_tap') or '--'} &nbsp;|&nbsp; <b>Hạnh kiểm:</b> {assessment.get('kq_ren_luyen') or '--'}</p>
          <p><b>Danh hiệu:</b> <span style='color:#0b8f6a; font-weight:700'>{assessment.get('danh_hieu') or '--'}</span></p>
          <p style='font-style:italic'>"{assessment.get('nhan_xet') or ''}"</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
