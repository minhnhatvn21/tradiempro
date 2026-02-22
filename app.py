from __future__ import annotations

import pandas as pd
import streamlit as st
from werkzeug.security import check_password_hash, generate_password_hash

from services.firebase_service import FirebaseService
from services.parser_service import (
    calculate_grade,
    clean_str,
    detect_context,
    extract_assessment,
    find_header,
    map_score_columns,
)
from ui.components import inject_global_styles, render_assessment_card, render_scores_table


def parse_and_upsert_scores(service: FirebaseService, df: pd.DataFrame) -> tuple[str, str]:
    context = detect_context(df)
    if not context:
        return "❌ Không tìm thấy năm học trong file.", "error"

    users = service.preload_user_map()
    row_count, col_count = df.shape
    upserts: list[tuple[str, str, str, str, dict]] = []
    students_updated = 0

    progress = st.progress(0.0)
    for r in range(row_count):
        if r % 50 == 0:
            progress.progress(min(r / max(1, row_count), 1.0))

        for c in range(col_count):
            value = str(df.iat[r, c]).strip()
            if "Mã HS" not in value:
                continue

            ma_hs = value.split(":")[-1].strip() if ":" in value else ""
            if not ma_hs:
                for offset in range(1, 6):
                    if c + offset < col_count:
                        candidate = str(df.iat[r, c + offset]).strip()
                        if len(candidate) > 4 and candidate[0].isdigit():
                            ma_hs = candidate
                            break
            ma_hs = ma_hs.replace(".0", "")
            user = users.get(ma_hs)
            if not user:
                continue

            khoi = calculate_grade(user.get("nien_khoa", ""), context.nam_hoc)
            if khoi == 0:
                continue
            students_updated += 1

            header_row, col_mon = find_header(df, r)
            if header_row == -1:
                continue

            mapped = map_score_columns(df, header_row, context.hoc_ky)
            current = header_row + 1
            last_row = current
            for _ in range(30):
                if current >= row_count:
                    break
                mon = str(df.iat[current, col_mon]).strip()
                if not mon or mon.lower() in {"nan", ""} or "kết quả" in mon.lower() or "xếp loại" in mon.lower():
                    last_row = current
                    break
                if mon.isdigit():
                    current += 1
                    continue

                tx = clean_str(df.iat[current, mapped["tx"]]) if mapped["tx"] != -1 else None
                gk = clean_str(df.iat[current, mapped["gk"]]) if mapped["gk"] != -1 else None
                ck = clean_str(df.iat[current, mapped["ck"]]) if mapped["ck"] != -1 else None
                tb = clean_str(df.iat[current, mapped["tb"]]) if mapped["tb"] != -1 else None
                if context.hoc_ky == "CaNam" and not tb:
                    current += 1
                    continue

                score_id = f"{user['id']}_{context.nam_hoc}_{context.hoc_ky}_{mon}"
                payload = {
                    "user_id": user["id"],
                    "mon_hoc": mon,
                    "nam_hoc": context.nam_hoc,
                    "hoc_ky": context.hoc_ky,
                    "khoi": khoi,
                    "ddg_tx": tx,
                    "ddg_gk": gk,
                    "ddg_ck": ck,
                    "dtb_mon": tb,
                }
                upserts.append(("scores", score_id, user["id"], context.nam_hoc, payload))
                current += 1
                last_row = current

            if context.hoc_ky == "CaNam":
                assessment = extract_assessment(df, last_row)
                if any(assessment.values()):
                    ass_id = f"{user['id']}_{context.nam_hoc}"
                    upserts.append(
                        (
                            "assessments",
                            ass_id,
                            user["id"],
                            context.nam_hoc,
                            {
                                "user_id": user["id"],
                                "nam_hoc": context.nam_hoc,
                                **assessment,
                            },
                        )
                    )

    service.commit_batch_rows(upserts)
    progress.empty()
    return f"Xử lý xong {students_updated} học sinh ({context.nam_hoc} - {context.hoc_ky}).", "success"


def render_login(service: FirebaseService) -> None:
    st.markdown("<div class='hero'><h2 style='margin:0'>🎓 Tra Cứu Điểm THPT</h2><p style='margin:6px 0 0'>Nền tảng nhanh, tối ưu cho điện thoại và máy tính</p></div>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1.3, 1])
    with c2:
        with st.form("login_form"):
            cccd = st.text_input("Số CCCD")
            password = st.text_input("Mật khẩu", type="password")
            submit = st.form_submit_button("Đăng nhập", type="primary", use_container_width=True)
            if submit:
                user = service.get_user_by_cccd(cccd)
                if not user or not check_password_hash(user.get("password_hash", ""), password):
                    st.error("Sai thông tin đăng nhập.")
                    return
                if user.get("is_admin") or user.get("login_status") == "full":
                    st.session_state.logged_in = True
                    st.session_state.user_data = user
                    st.rerun()

                remain = int(user.get("login_status", "0"))
                if remain <= 0:
                    st.error("🚫 Tài khoản đã hết lượt đăng nhập")
                    return
                service.db.collection("users").document(user["id"]).update({"login_status": str(remain - 1)})
                user["login_status"] = str(remain - 1)
                st.session_state.logged_in = True
                st.session_state.user_data = user
                st.rerun()


def render_student_ui(service: FirebaseService, user: dict) -> None:
    st.markdown(f"<div class='hero'><h3 style='margin:0'>👋 Xin chào, {user['ho_ten']}</h3><p style='margin:6px 0 0'>Theo dõi kết quả học tập mọi lúc, mọi nơi</p></div>", unsafe_allow_html=True)
    if st.button("Đăng xuất", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

    if check_password_hash(user["password_hash"], "123456"):
        st.warning("Bạn đang dùng mật khẩu mặc định. Vui lòng đổi mật khẩu.")
        with st.form("change_password"):
            new_pass = st.text_input("Mật khẩu mới", type="password")
            confirm = st.text_input("Xác nhận mật khẩu", type="password")
            if st.form_submit_button("Lưu", type="primary"):
                if new_pass != confirm:
                    st.error("Mật khẩu xác nhận không khớp")
                elif len(new_pass) < 6:
                    st.error("Mật khẩu phải có ít nhất 6 ký tự")
                elif new_pass == "123456":
                    st.error("Không sử dụng lại mật khẩu mặc định")
                else:
                    service.db.collection("users").document(user["id"]).update({"password_hash": generate_password_hash(new_pass)})
                    st.success("Đổi mật khẩu thành công. Vui lòng đăng nhập lại.")
                    st.session_state.logged_in = False
                    st.rerun()
        return

    start_year = int(user["nien_khoa"].split("-")[0])
    years_map = {10: f"{start_year}-{start_year + 1}", 11: f"{start_year + 1}-{start_year + 2}", 12: f"{start_year + 2}-{start_year + 3}"}
    tabs = st.tabs(["Lớp 10", "Lớp 11", "Lớp 12"])

    for grade, tab in zip([10, 11, 12], tabs):
        with tab:
            year = years_map[grade]
            hk1 = service.fetch_scores(user["id"], year, "HK1")
            hk2 = service.fetch_scores(user["id"], year, "HK2")
            both = service.fetch_scores(user["id"], year, "CaNam")
            assessment = service.fetch_assessment(user["id"], year)
            st.caption(f"Năm học: {year}")
            if not (hk1 or hk2 or both):
                st.info("📭 Chưa có dữ liệu")
                continue
            if hk1:
                st.markdown("#### 🍂 Học kỳ 1")
                render_scores_table(hk1, "HK1")
            if hk2:
                st.markdown("#### 🌸 Học kỳ 2")
                render_scores_table(hk2, "HK2")
            if both:
                st.markdown("#### 🏆 Cả năm")
                render_scores_table(both, "CaNam")
            if assessment:
                render_assessment_card(assessment)


def render_admin_ui(service: FirebaseService) -> None:
    st.markdown("<div class='hero'><h3 style='margin:0'>⚙️ Quản trị hệ thống</h3><p style='margin:6px 0 0'>Nhập dữ liệu nhanh với batch processing</p></div>", unsafe_allow_html=True)
    if st.button("Đăng xuất", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

    tab_upload, tab_manage = st.tabs(["📤 Upload dữ liệu", "👥 Quản lý user"])
    with tab_upload:
        st.markdown("<div class='mobile-note'>Hỗ trợ upload nhiều file điểm cùng lúc, tự nhận diện năm học và học kỳ.</div>", unsafe_allow_html=True)
        user_file = st.file_uploader("Import user từ Excel", type=["xls", "xlsx"], key="users")
        if user_file and st.button("Import user", type="primary"):
            df = pd.read_excel(user_file)
            df.columns = [str(c).strip().lower() for c in df.columns]
            created = 0
            for _, row in df.iterrows():
                cccd = str(row.get("cccd", row.get("so_cccd", ""))).strip().replace(".0", "")
                ma_hs = str(row.get("ma_hs", row.get("mã hs", ""))).strip().replace(".0", "")
                ho_ten = str(row.get("ho_ten", row.get("họ tên", ""))).strip()
                nien_khoa = str(row.get("nien_khoa", row.get("niên khóa", ""))).strip()
                if cccd and ma_hs and ho_ten and nien_khoa and service.upsert_user(cccd, ma_hs, ho_ten, nien_khoa):
                    created += 1
            st.success(f"Đã tạo mới {created} user")

        score_files = st.file_uploader("Upload file điểm", type=["xls", "xlsx"], accept_multiple_files=True, key="scores")
        if score_files and st.button("Xử lý điểm"):
            for file in score_files:
                engine = "xlrd" if file.name.endswith(".xls") else "openpyxl"
                data = pd.read_excel(file, header=None, engine=engine)
                message, status = parse_and_upsert_scores(service, data)
                if status == "success":
                    st.success(f"✅ {file.name}: {message}")
                else:
                    st.error(f"❌ {file.name}: {message}")

    with tab_manage:
        users = service.list_manageable_users()
        if not users:
            st.info("Chưa có user để quản lý")
            return

        records = []
        for u in users:
            records.append(
                {
                    "ID": u["id"],
                    "Mã HS": u["ma_hs"],
                    "Họ tên": u["ho_ten"],
                    "Không giới hạn": u["login_status"] == "full",
                    "Reset mật khẩu": False,
                }
            )

        edited = st.data_editor(pd.DataFrame(records), hide_index=True, disabled=["ID", "Mã HS", "Họ tên"], use_container_width=True)
        if st.button("Lưu thay đổi", type="primary"):
            batch = service.db.batch()
            for _, row in edited.iterrows():
                ref = service.db.collection("users").document(row["ID"])
                updates = {"login_status": "full" if row["Không giới hạn"] else "5"}
                if row["Reset mật khẩu"]:
                    updates["password_hash"] = generate_password_hash("123456")
                batch.update(ref, updates)
            batch.commit()
            st.success("Cập nhật thành công")


def main() -> None:
    st.set_page_config(page_title="EduScore Pro", page_icon="🎓", layout="wide")
    inject_global_styles()

    st.session_state.setdefault("logged_in", False)
    st.session_state.setdefault("user_data", None)

    service = FirebaseService()
    if not st.session_state.logged_in:
        render_login(service)
        return

    user = service.get_user_by_cccd(st.session_state.user_data["so_cccd"])
    st.session_state.user_data = user
    if user.get("is_admin"):
        render_admin_ui(service)
    else:
        render_student_ui(service, user)


if __name__ == "__main__":
    main()
