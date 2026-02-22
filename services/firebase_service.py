from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import firebase_admin
import streamlit as st
from firebase_admin import credentials, firestore
from werkzeug.security import generate_password_hash


@dataclass
class UploadResult:
    filename: str
    message: str
    status: str


class FirebaseService:
    def __init__(self) -> None:
        if not firebase_admin._apps:
            key_dict = dict(st.secrets["firebase"])
            firebase_admin.initialize_app(credentials.Certificate(key_dict))
        self.db = firestore.client()
        self._ensure_admin_account()

    def _ensure_admin_account(self) -> None:
        admin_docs = self.db.collection("users").where("so_cccd", "==", "admin").limit(1).get()
        if admin_docs:
            return
        self.db.collection("users").add(
            {
                "so_cccd": "admin",
                "ho_ten": "Quản Trị Viên",
                "is_admin": True,
                "nien_khoa": "System",
                "login_status": "full",
                "password_hash": generate_password_hash("admin123"),
            }
        )

    def get_user_by_cccd(self, cccd: str) -> dict[str, Any] | None:
        docs = self.db.collection("users").where("so_cccd", "==", cccd).limit(1).stream()
        for doc in docs:
            data = doc.to_dict()
            data["id"] = doc.id
            return data
        return None

    def upsert_user(self, cccd: str, ma_hs: str, ho_ten: str, nien_khoa: str, status: str = "5") -> bool:
        existing = self.get_user_by_cccd(cccd)
        if existing:
            self.db.collection("users").document(existing["id"]).update(
                {"ma_hs": ma_hs, "ho_ten": ho_ten, "nien_khoa": nien_khoa}
            )
            return False
        self.db.collection("users").add(
            {
                "so_cccd": cccd,
                "ma_hs": ma_hs,
                "ho_ten": ho_ten,
                "nien_khoa": nien_khoa,
                "login_status": status,
                "is_admin": False,
                "password_hash": generate_password_hash("123456"),
            }
        )
        return True

    def fetch_scores(self, user_id: str, nam_hoc: str, hoc_ky: str) -> list[dict[str, Any]]:
        docs = (
            self.db.collection("scores")
            .where("user_id", "==", user_id)
            .where("nam_hoc", "==", nam_hoc)
            .where("hoc_ky", "==", hoc_ky)
            .stream()
        )
        return [doc.to_dict() for doc in docs]

    def fetch_assessment(self, user_id: str, nam_hoc: str) -> dict[str, Any] | None:
        docs = (
            self.db.collection("assessments")
            .where("user_id", "==", user_id)
            .where("nam_hoc", "==", nam_hoc)
            .limit(1)
            .stream()
        )
        for doc in docs:
            return doc.to_dict()
        return None

    def preload_user_map(self) -> dict[str, dict[str, str]]:
        users = self.db.collection("users").where("is_admin", "==", False).stream()
        output: dict[str, dict[str, str]] = {}
        for doc in users:
            user = doc.to_dict()
            ma_hs = user.get("ma_hs")
            if not ma_hs:
                continue
            output[str(ma_hs)] = {"id": doc.id, "nien_khoa": user.get("nien_khoa", "")}
        return output

    def commit_batch_rows(self, rows: list[tuple[str, str, str, str, dict[str, Any]]]) -> None:
        batch = self.db.batch()
        count = 0
        for collection, doc_id, _, _, payload in rows:
            batch.set(self.db.collection(collection).document(doc_id), payload)
            count += 1
            if count >= 400:
                batch.commit()
                batch = self.db.batch()
                count = 0
        if count:
            batch.commit()

    def list_manageable_users(self, limit: int = 200) -> list[dict[str, Any]]:
        users = self.db.collection("users").where("is_admin", "==", False).limit(limit).stream()
        result: list[dict[str, Any]] = []
        for doc in users:
            user = doc.to_dict()
            result.append(
                {
                    "id": doc.id,
                    "ma_hs": user.get("ma_hs"),
                    "ho_ten": user.get("ho_ten"),
                    "login_status": user.get("login_status", "5"),
                }
            )
        return result
