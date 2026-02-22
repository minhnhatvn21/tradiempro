# EduScore Pro (Streamlit + Firebase)

Ứng dụng tra cứu điểm tối ưu cho học sinh và quản trị nhà trường.

## Chạy ứng dụng Streamlit (khuyến nghị)

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Cấu hình secrets

Tạo `.streamlit/secrets.toml`:

```toml
[firebase]
type = "service_account"
project_id = "..."
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "..."
client_id = "..."
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "..."
```

## Lưu ý deploy Vercel

- Vercel phù hợp cho static/serverless API, **không phù hợp để chạy full Streamlit UI**.
- Repo đã bổ sung `vercel.json`, `public/index.html` và `api/index.py` để tránh lỗi `404 NOT_FOUND` khi mở domain Vercel.
- Endpoint kiểm tra trạng thái sau deploy: `/api`.
- Để chạy giao diện Streamlit đầy đủ, nên deploy trên Streamlit Community Cloud, Render hoặc Railway.
