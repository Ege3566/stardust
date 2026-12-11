import hashlib
import secrets
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "admin_panel.db"

app = Flask(__name__, static_folder=str(BASE_DIR), static_url_path="")
CORS(app)


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def now_ms() -> int:
    return int(datetime.now().timestamp() * 1000)


def add_log(conn: sqlite3.Connection, text: str) -> None:
    conn.execute("INSERT INTO logs (text, time) VALUES (?, ?)", (text, now_ms()))


def init_db() -> None:
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                role TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                time INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                username TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS announcements (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                tag TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS site_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visitor_id TEXT NOT NULL,
                visited_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            """
        )

        # Varsayılan admin hesabı (yoksa ekle)
        if not conn.execute("SELECT 1 FROM accounts WHERE username = ?", ("admin",)).fetchone():
            ts = now_ms()
            conn.execute(
                "INSERT INTO accounts (username, password_hash) VALUES (?, ?)",
                ("admin", hash_pw("1234")),
            )
            conn.execute(
                "INSERT OR IGNORE INTO users (id, username, role, created_at) VALUES (?, ?, ?, ?)",
                (secrets.token_hex(8), "admin", "Admin", ts),
            )
            add_log(conn, "SQLite veritabanı başlatıldı (Varsayılan hesap: admin / 1234)")

        # Varsayılan site içerikleri (yoksa ekle)
        defaults = {
            "hero_title": "STARDUST",
            "hero_subtitle": "ROKET TAKIMI",
            "hero_text": "Bir roketin her parçasını merakla ele alıyor, inceliyor; elektroniğinden yazılımına, tasarımından testlerine kadar birlikte geliştiriyoruz.",
            "about_p1": "2023 yılından bu yana Havacılık ve uzay teknolojileri alanında yerli mühendislik çözümleri geliştirmek amacıyla kurulan Stardust Roket Takımı, teorik mühendislik bilgisini saha tecrübesiyle birleştiren donanımlı bir ekipten oluşmaktadır. TEKNOFEST Roket Yarışmaları başta olmak üzere farklı kategorilerde tasarlayıp ürettiğimiz suborbital roket sistemleriyle yüksek irtifa uçuşlarında görev yükü entegrasyonu, otonom kurtarma ve telemetri veri aktarımı alanlarında özgün çözümler sunuyoruz.",
            "about_p2": "Görev anlayışımız; aerodinamik tasarımdan gövde imalatına, aviyonik yazılımlardan piroteknik kurtarma mekanizmalarına kadar tüm alt sistemleri uluslararası havacılık standartlarına ve yarışma şartnamelerine tam uyumla geliştirmektir.",
        }
        for k, v in defaults.items():
            conn.execute("INSERT OR IGNORE INTO site_settings (key, value) VALUES (?, ?)", (k, v))


# --- SAYFA ROTALARI ---
@app.get("/")
def serve_site():
    return send_from_directory(BASE_DIR, "index.html")


@app.get("/admin")
@app.get("/admin-paneli.html")
def serve_admin():
    if (BASE_DIR / "admin-paneli.html").exists():
        return send_from_directory(BASE_DIR, "admin-paneli.html")
    return send_from_directory(BASE_DIR, "admin-paneli_2.html")


# --- KİMLİK DOĞRULAMA ---
@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    if not username:
        return jsonify({"error": "Kullanıcı adı boş olamaz."}), 400
    if len(password) < 4:
        return jsonify({"error": "Şifre en az 4 karakter olmalı."}), 400

    with get_db() as conn:
        if conn.execute("SELECT 1 FROM accounts WHERE LOWER(username) = LOWER(?)", (username,)).fetchone():
            return jsonify({"error": "Bu kullanıcı adı zaten alınmış."}), 400

        ts = now_ms()
        token = secrets.token_hex(16)
        # İlk kayıt olan kullanıcı yoksa Admin, varsa Üye rolü ver
        has_admin = conn.execute("SELECT 1 FROM users WHERE role = 'Admin'").fetchone()
        role = "Üye" if has_admin else "Admin"

        conn.execute("INSERT INTO accounts VALUES (?, ?)", (username, hash_pw(password)))
        conn.execute(
            "INSERT OR IGNORE INTO users (id, username, role, created_at) VALUES (?, ?, ?, ?)",
            (secrets.token_hex(8), username, role, ts),
        )
        conn.execute("INSERT INTO sessions VALUES (?, ?)", (token, username))
        add_log(conn, f"Yeni kayıt oluşturuldu: {username} ({role})")

    return jsonify({"token": token, "username": username, "role": role, "message": "Kayıt başarılı!"})


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    with get_db() as conn:
        acc = conn.execute(
            "SELECT username, password_hash FROM accounts WHERE LOWER(username) = LOWER(?)",
            (username,),
        ).fetchone()
        if not acc or acc["password_hash"] != hash_pw(password):
            return jsonify({"error": "Kullanıcı adı veya şifre hatalı."}), 401

        user_row = conn.execute(
            "SELECT role FROM users WHERE LOWER(username) = LOWER(?)",
            (acc["username"],),
        ).fetchone()
        role = user_row["role"] if user_row else "Üye"

        token = secrets.token_hex(16)
        conn.execute("INSERT INTO sessions VALUES (?, ?)", (token, acc["username"]))
        add_log(conn, f"Giriş yapıldı: {acc['username']}")

    return jsonify({"token": token, "username": acc["username"], "role": role, "message": "Giriş başarılı!"})


@app.post("/api/logout")
def logout():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    with get_db() as conn:
        if username:
            conn.execute("DELETE FROM sessions WHERE username = ?", (username,))
            add_log(conn, f"Çıkış yapıldı: {username}")
    return jsonify({"ok": True})


# --- ZİYARETÇİ ANALİTİĞİ ---
@app.post("/api/visit")
def track_visit():
    data = request.get_json(silent=True) or {}
    visitor_id = str(data.get("visitorId", "")).strip() or secrets.token_hex(8)
    ts = now_ms()
    one_hour_ago = ts - (60 * 60 * 1000)

    with get_db() as conn:
        # Aynı ziyaretçiyi 1 saat içinde tekrar sayma
        recent = conn.execute(
            "SELECT 1 FROM visits WHERE visitor_id = ? AND visited_at > ?",
            (visitor_id, one_hour_ago),
        ).fetchone()
        if not recent:
            conn.execute("INSERT INTO visits (visitor_id, visited_at) VALUES (?, ?)", (visitor_id, ts))

    return jsonify({"ok": True})


def get_visit_stats(conn: sqlite3.Connection) -> dict:
    now = datetime.now()
    start_of_day = int(datetime(now.year, now.month, now.day).timestamp() * 1000)
    week_ago = int((now - timedelta(days=7)).timestamp() * 1000)
    month_ago = int((now - timedelta(days=30)).timestamp() * 1000)

    daily = conn.execute("SELECT COUNT(*) AS c FROM visits WHERE visited_at >= ?", (start_of_day,)).fetchone()["c"]
    weekly = conn.execute("SELECT COUNT(*) AS c FROM visits WHERE visited_at >= ?", (week_ago,)).fetchone()["c"]
    monthly = conn.execute("SELECT COUNT(*) AS c FROM visits WHERE visited_at >= ?", (month_ago,)).fetchone()["c"]
    total = conn.execute("SELECT COUNT(*) AS c FROM visits").fetchone()["c"]
    return {"daily": daily, "weekly": weekly, "monthly": monthly, "total": total}


# --- SON KULLANICI SİTE VERİSİ ---
@app.get("/api/public-site")
def public_site():
    with get_db() as conn:
        settings_rows = conn.execute("SELECT key, value FROM site_settings").fetchall()
        settings = {r["key"]: r["value"] for r in settings_rows}
        announcements = [
            dict(r)
            for r in conn.execute(
                "SELECT id, title, tag, content, created_at AS createdAt FROM announcements ORDER BY created_at DESC"
            )
        ]
    return jsonify({"settings": settings, "announcements": announcements})


# --- ADMIN PANELİ DURUMU ---
@app.get("/api/state")
def get_state():
    with get_db() as conn:
        users = [
            dict(r)
            for r in conn.execute(
                "SELECT id, username, role, created_at AS createdAt FROM users ORDER BY created_at DESC"
            )
        ]
        logs = [dict(r) for r in conn.execute("SELECT text, time FROM logs ORDER BY id DESC LIMIT 40")]
        announcements = [
            dict(r)
            for r in conn.execute(
                "SELECT id, title, tag, content, created_at AS createdAt FROM announcements ORDER BY created_at DESC"
            )
        ]
        messages = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, email, message, created_at AS createdAt FROM messages ORDER BY created_at DESC"
            )
        ]
        settings = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM site_settings").fetchall()}
        visits = get_visit_stats(conn)

    return jsonify(
        {
            "users": users,
            "logs": logs,
            "announcements": announcements,
            "messages": messages,
            "settings": settings,
            "visits": visits,
        }
    )


# --- KULLANICI YÖNETİMİ ---
@app.post("/api/users")
def create_user():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    role = str(data.get("role", "Üye")).strip() or "Üye"
    if not username:
        return jsonify({"error": "Kullanıcı adı boş olamaz."}), 400

    with get_db() as conn:
        if conn.execute("SELECT 1 FROM users WHERE LOWER(username) = LOWER(?)", (username,)).fetchone():
            return jsonify({"error": "Bu kullanıcı zaten listede mevcut."}), 400
        conn.execute(
            "INSERT INTO users (id, username, role, created_at) VALUES (?, ?, ?, ?)",
            (secrets.token_hex(8), username, role, now_ms()),
        )
        add_log(conn, f"Kullanıcı eklendi: {username} ({role})")
    return jsonify({"ok": True})


@app.patch("/api/users/<user_id>/role")
def cycle_role(user_id: str):
    roles = ["Üye", "Editör", "Admin"]
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            return jsonify({"error": "Kullanıcı bulunamadı."}), 404
        idx = roles.index(user["role"]) if user["role"] in roles else 0
        next_role = roles[(idx + 1) % len(roles)]
        conn.execute("UPDATE users SET role = ? WHERE id = ?", (next_role, user_id))
        add_log(conn, f'{user["username"]} rolü "{next_role}" olarak güncellendi')
    return jsonify({"ok": True})


@app.delete("/api/users/<user_id>")
def delete_user(user_id: str):
    with get_db() as conn:
        user = conn.execute("SELECT username FROM users WHERE id = ?", (user_id,)).fetchone()
        if user:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            add_log(conn, f'Kullanıcı silindi: {user["username"]}')
    return jsonify({"ok": True})


# --- DUYURU YÖNETİMİ ---
@app.post("/api/announcements")
def create_announcement():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    tag = str(data.get("tag", "Duyuru")).strip() or "Duyuru"
    content = str(data.get("content", "")).strip()

    if not title or not content:
        return jsonify({"error": "Duyuru başlığı ve içeriği zorunludur."}), 400

    with get_db() as conn:
        conn.execute(
            "INSERT INTO announcements (id, title, tag, content, created_at) VALUES (?, ?, ?, ?, ?)",
            (secrets.token_hex(8), title, tag, content, now_ms()),
        )
        add_log(conn, f"Yeni duyuru yayınlandı: {title}")
    return jsonify({"ok": True})


@app.delete("/api/announcements/<ann_id>")
def delete_announcement(ann_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT title FROM announcements WHERE id = ?", (ann_id,)).fetchone()
        if row:
            conn.execute("DELETE FROM announcements WHERE id = ?", (ann_id,))
            add_log(conn, f"Duyuru silindi: {row['title']}")
    return jsonify({"ok": True})


# --- SİTE İÇERİĞİ DÜZENLEME ---
@app.post("/api/settings")
def update_settings():
    data = request.get_json(silent=True) or {}
    allowed = {"hero_title", "hero_subtitle", "hero_text", "about_p1", "about_p2"}
    with get_db() as conn:
        for k, v in data.items():
            if k in allowed:
                conn.execute(
                    "INSERT INTO site_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (k, str(v).strip()),
                )
        add_log(conn, "Site içerik ayarları güncellendi")
    return jsonify({"ok": True})


# --- İLETİŞİM MESAJLARI ---
@app.post("/api/contact")
def contact():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()
    message = str(data.get("message", "")).strip()

    if not name or not email or not message:
        return jsonify({"error": "Lütfen tüm alanları doldurun."}), 400

    with get_db() as conn:
        conn.execute(
            "INSERT INTO messages (id, name, email, message, created_at) VALUES (?, ?, ?, ?, ?)",
            (secrets.token_hex(8), name, email, message, now_ms()),
        )
        add_log(conn, f"Yeni iletişim mesajı alındı: {name} ({email})")
    return jsonify({"message": "Mesajınız başarıyla iletildi! En kısa sürede dönüş yapacağız."})


@app.delete("/api/messages/<msg_id>")
def delete_message(msg_id: str):
    with get_db() as conn:
        conn.execute("DELETE FROM messages WHERE id = ?", (msg_id,))
        add_log(conn, "İletişim mesajı silindi")
    return jsonify({"ok": True})


@app.delete("/api/logs")
def clear_logs():
    with get_db() as conn:
        conn.execute("DELETE FROM logs")
    return jsonify({"ok": True})


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)