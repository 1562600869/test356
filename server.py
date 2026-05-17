#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import http.server
import socketserver
import json
import urllib.parse
import os
import datetime
import random
import string
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'platform.db')

SERVICE_CATEGORIES = {
    "家政": ["保洁", "搬家", "修缮", "家电维修"],
    "美食": ["外卖", "食材配送"],
    "健康": ["按摩", "理发上门", "医疗咨询"],
    "教育": ["家教", "才艺课"]
}

SERVICE_DURATION = {
    "保洁": 120,
    "搬家": 240,
    "修缮": 180,
    "家电维修": 120,
    "外卖": 60,
    "食材配送": 60,
    "按摩": 90,
    "理发上门": 60,
    "医疗咨询": 30,
    "家教": 120,
    "才艺课": 90
}


def generate_id():
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=12))


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS providers (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            service_type TEXT NOT NULL,
            city TEXT NOT NULL,
            district TEXT NOT NULL,
            price INTEGER NOT NULL,
            work_hours TEXT NOT NULL,
            cert_url TEXT,
            holiday_markup INTEGER DEFAULT 0,
            avg_rating REAL DEFAULT 0,
            review_count INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            provider_id TEXT NOT NULL,
            provider_name TEXT NOT NULL,
            category TEXT NOT NULL,
            service_type TEXT NOT NULL,
            user_name TEXT NOT NULL,
            user_phone TEXT NOT NULL,
            service_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            address TEXT NOT NULL,
            base_price INTEGER NOT NULL,
            final_price INTEGER NOT NULL,
            is_holiday INTEGER DEFAULT 0,
            holiday_surcharge INTEGER DEFAULT 0,
            status TEXT DEFAULT '待确认',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (provider_id) REFERENCES providers (id)
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            id TEXT PRIMARY KEY,
            order_id TEXT NOT NULL,
            provider_id TEXT NOT NULL,
            rating INTEGER NOT NULL,
            content TEXT NOT NULL,
            images TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (order_id) REFERENCES orders (id),
            FOREIGN KEY (provider_id) REFERENCES providers (id)
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS holidays (
            date TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            surcharge_rate INTEGER DEFAULT 0
        )
    ''')

    c.execute('SELECT COUNT(*) FROM providers')
    if c.fetchone()[0] == 0:
        sample_providers = [
            ("阳光家政", "家政", "保洁", "北京", "朝阳区", 8000, "08:00-18:00", "https://example.com/cert1.jpg", 20),
            ("快捷搬家", "家政", "搬家", "北京", "海淀区", 30000, "07:00-20:00", "https://example.com/cert2.jpg", 30),
            ("老李修缮", "家政", "修缮", "上海", "浦东新区", 15000, "09:00-17:00", "https://example.com/cert3.jpg", 15),
            ("快修家电", "家政", "家电维修", "广州", "天河区", 12000, "08:00-21:00", "https://example.com/cert4.jpg", 25),
            ("美味轩", "美食", "外卖", "北京", "朝阳区", 5000, "10:00-22:00", "https://example.com/cert5.jpg", 10),
            ("鲜配送", "美食", "食材配送", "上海", "静安区", 8000, "06:00-20:00", "https://example.com/cert6.jpg", 20),
            ("康泰按摩", "健康", "按摩", "北京", "朝阳区", 20000, "10:00-23:00", "https://example.com/cert7.jpg", 40),
            ("上门理发师小王", "健康", "理发上门", "深圳", "南山区", 6000, "09:00-20:00", "https://example.com/cert8.jpg", 30),
            ("在线问诊李医生", "健康", "医疗咨询", "北京", "西城区", 5000, "09:00-18:00", "https://example.com/cert9.jpg", 15),
            ("张老师家教", "教育", "家教", "上海", "徐汇区", 15000, "18:00-21:00", "https://example.com/cert10.jpg", 20),
            ("才艺中心", "教育", "才艺课", "北京", "海淀区", 25000, "09:00-20:00", "https://example.com/cert11.jpg", 25),
        ]
        for p in sample_providers:
            pid = generate_id()
            rating = round(random.uniform(3.5, 5.0), 1)
            review_count = random.randint(5, 50)
            c.execute('''
                INSERT INTO providers (id, name, category, service_type, city, district, price, work_hours, cert_url, holiday_markup, avg_rating, review_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (pid, p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7], p[8], rating, review_count))

    c.execute('SELECT COUNT(*) FROM holidays')
    if c.fetchone()[0] == 0:
        sample_holidays = [
            ("2026-01-01", "元旦", 20),
            ("2026-01-28", "春节", 30),
            ("2026-01-29", "春节", 30),
            ("2026-01-30", "春节", 30),
            ("2026-01-31", "春节", 30),
            ("2026-02-01", "春节", 30),
            ("2026-02-02", "春节", 30),
            ("2026-04-04", "清明节", 20),
            ("2026-04-05", "清明节", 20),
            ("2026-05-01", "劳动节", 25),
            ("2026-06-18", "端午节", 20),
            ("2026-09-06", "中秋节", 20),
            ("2026-09-07", "中秋节", 20),
            ("2026-10-01", "国庆节", 30),
            ("2026-10-02", "国庆节", 30),
            ("2026-10-03", "国庆节", 30),
            ("2026-10-04", "国庆节", 30),
            ("2026-10-05", "国庆节", 30),
            ("2026-10-06", "国庆节", 30),
            ("2026-10-07", "国庆节", 30),
        ]
        c.executemany('INSERT INTO holidays (date, name, surcharge_rate) VALUES (?, ?, ?)', sample_holidays)

    conn.commit()
    conn.close()


def row_to_dict(row):
    return {key: row[key] for key in row.keys()} if row else None


def calculate_end_time(start_time_str, service_type):
    duration = SERVICE_DURATION.get(service_type, 60)
    h, m = map(int, start_time_str.split(':'))
    total_minutes = h * 60 + m + duration
    end_h = total_minutes // 60
    end_m = total_minutes % 60
    return f"{end_h:02d}:{end_m:02d}"


def check_time_overlap(conn, provider_id, service_date, start_time, end_time, exclude_order_id=None):
    c = conn.cursor()
    query = '''
        SELECT COUNT(*) FROM orders 
        WHERE provider_id = ? 
        AND service_date = ?
        AND status NOT IN ('已取消')
        AND start_time < ? 
        AND end_time > ?
    '''
    params = [provider_id, service_date, end_time, start_time]
    if exclude_order_id:
        query += ' AND id != ?'
        params.append(exclude_order_id)
    c.execute(query, params)
    return c.fetchone()[0] > 0


def get_holiday_surcharge(conn, date):
    c = conn.cursor()
    c.execute('SELECT surcharge_rate FROM holidays WHERE date = ?', (date,))
    row = c.fetchone()
    return row['surcharge_rate'] if row else 0


class RequestHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self.serve_file("index.html", "text/html; charset=utf-8")
        elif path == "/style.css":
            self.serve_file("style.css", "text/css; charset=utf-8")
        elif path == "/app.js":
            self.serve_file("app.js", "application/javascript; charset=utf-8")
        elif path == "/api/categories":
            self.send_json(SERVICE_CATEGORIES)
        elif path == "/api/providers":
            self.handle_get_providers(parsed)
        elif path.startswith("/api/provider/"):
            pid = path.split("/")[-1]
            self.handle_get_provider(pid)
        elif path == "/api/orders":
            self.handle_get_orders(parsed)
        elif path.startswith("/api/order/"):
            oid = path.split("/")[-1]
            self.handle_get_order(oid)
        elif path == "/api/reviews":
            self.handle_get_reviews(parsed)
        elif path == "/api/holidays":
            self.handle_get_holidays()
        elif path.startswith("/api/holiday/"):
            date = path.split("/")[-1]
            self.handle_get_holiday(date)
        else:
            self.send_error_json(404, "Not found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")
        data = json.loads(body) if body else {}

        if path == "/api/provider/register":
            self.handle_register_provider(data)
        elif path == "/api/order/create":
            self.handle_create_order(data)
        elif path.startswith("/api/order/") and path.endswith("/status"):
            oid = path.split("/")[-2]
            self.handle_update_order_status(oid, data)
        elif path == "/api/review/submit":
            self.handle_submit_review(data)
        elif path == "/api/check-availability":
            self.handle_check_availability(data)
        elif path == "/api/holiday/create":
            self.handle_create_holiday(data)
        elif path == "/api/holiday/update":
            self.handle_update_holiday(data)
        elif path == "/api/holiday/delete":
            self.handle_delete_holiday(data)
        else:
            self.send_error_json(404, "Not found")

    def handle_get_providers(self, parsed):
        params = urllib.parse.parse_qs(parsed.query)
        conn = get_db()
        c = conn.cursor()

        query = 'SELECT * FROM providers WHERE 1=1'
        query_params = []

        if "category" in params:
            query += ' AND category = ?'
            query_params.append(params["category"][0])
        if "service_type" in params:
            query += ' AND service_type = ?'
            query_params.append(params["service_type"][0])
        if "city" in params:
            query += ' AND city = ?'
            query_params.append(params["city"][0])
        if "district" in params:
            query += ' AND district LIKE ?'
            query_params.append(f'%{params["district"][0]}%')

        if "sort" in params and params["sort"][0] == "price":
            query += ' ORDER BY price ASC'
        else:
            query += ' ORDER BY avg_rating DESC'

        c.execute(query, query_params)
        providers = [row_to_dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(providers)

    def handle_get_provider(self, pid):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM providers WHERE id = ?', (pid,))
        provider = row_to_dict(c.fetchone())
        conn.close()
        if provider:
            self.send_json(provider)
        else:
            self.send_error_json(404, "Provider not found")

    def handle_get_orders(self, parsed):
        params = urllib.parse.parse_qs(parsed.query)
        conn = get_db()
        c = conn.cursor()

        query = 'SELECT * FROM orders WHERE 1=1'
        query_params = []

        if "user" in params:
            query += ' AND user_name = ?'
            query_params.append(params["user"][0])
        if "provider" in params:
            query += ' AND provider_id = ?'
            query_params.append(params["provider"][0])

        query += ' ORDER BY created_at DESC'
        c.execute(query, query_params)
        orders = [row_to_dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(orders)

    def handle_get_order(self, oid):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM orders WHERE id = ?', (oid,))
        order = row_to_dict(c.fetchone())
        conn.close()
        if order:
            self.send_json(order)
        else:
            self.send_error_json(404, "Order not found")

    def handle_get_reviews(self, parsed):
        params = urllib.parse.parse_qs(parsed.query)
        conn = get_db()
        c = conn.cursor()

        query = 'SELECT * FROM reviews WHERE 1=1'
        query_params = []

        if "provider" in params:
            query += ' AND provider_id = ?'
            query_params.append(params["provider"][0])

        query += ' ORDER BY created_at DESC'
        c.execute(query, query_params)
        reviews = [row_to_dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(reviews)

    def handle_get_holidays(self):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM holidays ORDER BY date')
        holidays = [row_to_dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(holidays)

    def handle_get_holiday(self, date):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM holidays WHERE date = ?', (date,))
        holiday = row_to_dict(c.fetchone())
        conn.close()
        if holiday:
            self.send_json(holiday)
        else:
            self.send_json({"date": date, "name": None, "surcharge_rate": 0})

    def handle_register_provider(self, data):
        required = ["name", "category", "service_type", "city", "district", "price", "work_hours"]
        if not all(k in data for k in required):
            self.send_error_json(400, "Missing required fields")
            return

        conn = get_db()
        c = conn.cursor()

        pid = generate_id()
        c.execute('''
            INSERT INTO providers (id, name, category, service_type, city, district, price, work_hours, cert_url, holiday_markup, avg_rating, review_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)
        ''', (
            pid,
            data["name"],
            data["category"],
            data["service_type"],
            data["city"],
            data["district"],
            int(data["price"]),
            data["work_hours"],
            data.get("cert_url", ""),
            int(data.get("holiday_markup", 0))
        ))

        conn.commit()
        c.execute('SELECT * FROM providers WHERE id = ?', (pid,))
        provider = row_to_dict(c.fetchone())
        conn.close()

        self.send_json({"success": True, "id": pid, "provider": provider})

    def handle_create_order(self, data):
        required = ["provider_id", "user_name", "user_phone", "service_date", "start_time", "address"]
        if not all(k in data for k in required):
            self.send_error_json(400, "Missing required fields")
            return

        conn = get_db()
        c = conn.cursor()

        pid = data["provider_id"]
        c.execute('SELECT * FROM providers WHERE id = ?', (pid,))
        provider = c.fetchone()
        if not provider:
            conn.close()
            self.send_error_json(404, "Provider not found")
            return

        service_date = data["service_date"]
        start_time = data["start_time"]
        end_time = calculate_end_time(start_time, provider["service_type"])

        if check_time_overlap(conn, pid, service_date, start_time, end_time):
            conn.close()
            self.send_error_json(400, "该时间段已被预约")
            return

        surcharge_rate = get_holiday_surcharge(conn, service_date)
        is_holiday = surcharge_rate > 0
        base_price = provider["price"]
        holiday_surcharge = 0

        if is_holiday:
            provider_markup = provider["holiday_markup"]
            total_surcharge = max(surcharge_rate, provider_markup)
            holiday_surcharge = int(base_price * total_surcharge / 100)

        final_price = base_price + holiday_surcharge

        oid = generate_id()
        c.execute('''
            INSERT INTO orders (id, provider_id, provider_name, category, service_type, user_name, user_phone,
                               service_date, start_time, end_time, address, base_price, final_price,
                               is_holiday, holiday_surcharge, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '待确认')
        ''', (
            oid,
            pid,
            provider["name"],
            provider["category"],
            provider["service_type"],
            data["user_name"],
            data["user_phone"],
            service_date,
            start_time,
            end_time,
            data["address"],
            base_price,
            final_price,
            1 if is_holiday else 0,
            holiday_surcharge
        ))

        conn.commit()
        c.execute('SELECT * FROM orders WHERE id = ?', (oid,))
        order = row_to_dict(c.fetchone())
        conn.close()

        self.send_json({"success": True, "id": oid, "order": order})

    def handle_update_order_status(self, oid, data):
        new_status = data.get("status")
        valid_statuses = ["待确认", "已接单", "服务中", "已完成", "已取消"]
        if new_status not in valid_statuses:
            self.send_error_json(400, "Invalid status")
            return

        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM orders WHERE id = ?', (oid,))
        order = c.fetchone()
        if not order:
            conn.close()
            self.send_error_json(404, "Order not found")
            return

        c.execute('UPDATE orders SET status = ? WHERE id = ?', (new_status, oid))
        conn.commit()
        c.execute('SELECT * FROM orders WHERE id = ?', (oid,))
        updated_order = row_to_dict(c.fetchone())
        conn.close()

        self.send_json({"success": True, "order": updated_order})

    def handle_submit_review(self, data):
        required = ["order_id", "provider_id", "rating", "content"]
        if not all(k in data for k in required):
            self.send_error_json(400, "Missing required fields")
            return

        conn = get_db()
        c = conn.cursor()

        oid = data["order_id"]
        pid = data["provider_id"]

        c.execute('SELECT * FROM orders WHERE id = ?', (oid,))
        if not c.fetchone():
            conn.close()
            self.send_error_json(404, "Order not found")
            return

        c.execute('SELECT * FROM providers WHERE id = ?', (pid,))
        provider = c.fetchone()
        if not provider:
            conn.close()
            self.send_error_json(404, "Provider not found")
            return

        rid = generate_id()
        c.execute('''
            INSERT INTO reviews (id, order_id, provider_id, rating, content, images)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            rid,
            oid,
            pid,
            int(data["rating"]),
            data["content"],
            json.dumps(data.get("images", []))
        ))

        new_rating = int(data["rating"])
        current_avg = provider["avg_rating"]
        current_count = provider["review_count"]

        new_avg = (current_avg * current_count + new_rating) / (current_count + 1)
        new_count = current_count + 1

        c.execute('''
            UPDATE providers 
            SET avg_rating = ?, review_count = ?
            WHERE id = ?
        ''', (round(new_avg, 1), new_count, pid))

        c.execute('UPDATE orders SET status = ? WHERE id = ?', ("已评价", oid))

        conn.commit()
        conn.close()

        self.send_json({
            "success": True,
            "id": rid,
            "new_rating": round(new_avg, 1)
        })

    def handle_check_availability(self, data):
        pid = data.get("provider_id")
        date = data.get("date")
        if not pid or not date:
            self.send_error_json(400, "Missing parameters")
            return

        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM providers WHERE id = ?', (pid,))
        provider = c.fetchone()
        if not provider:
            conn.close()
            self.send_error_json(404, "Provider not found")
            return

        duration = SERVICE_DURATION.get(provider["service_type"], 60)

        c.execute('''
            SELECT start_time, end_time FROM orders 
            WHERE provider_id = ? AND service_date = ? AND status NOT IN ('已取消')
        ''', (pid, date))
        booked = [{"start": row["start_time"], "end": row["end_time"]} for row in c.fetchall()]

        all_times = []
        for h in range(8, 22):
            all_times.append(f"{h:02d}:00")
            all_times.append(f"{h:02d}:30")

        available_times = []
        for t in all_times:
            t_end = calculate_end_time(t, provider["service_type"])
            overlaps = False
            for b in booked:
                if t < b["end"] and t_end > b["start"]:
                    overlaps = True
                    break
            if not overlaps:
                available_times.append(t)

        surcharge_rate = get_holiday_surcharge(conn, date)
        booked_times = [b["start"] for b in booked]

        conn.close()
        self.send_json({
            "booked": booked_times,
            "available": available_times,
            "is_holiday": surcharge_rate > 0,
            "surcharge_rate": surcharge_rate
        })

    def handle_create_holiday(self, data):
        required = ["date", "name", "surcharge_rate"]
        if not all(k in data for k in required):
            self.send_error_json(400, "Missing required fields")
            return

        conn = get_db()
        c = conn.cursor()
        try:
            c.execute('''
                INSERT INTO holidays (date, name, surcharge_rate)
                VALUES (?, ?, ?)
            ''', (data["date"], data["name"], int(data["surcharge_rate"])))
            conn.commit()
            self.send_json({"success": True, "date": data["date"]})
        except sqlite3.IntegrityError:
            conn.close()
            self.send_error_json(400, "Holiday already exists")
            return
        conn.close()

    def handle_update_holiday(self, data):
        required = ["date", "name", "surcharge_rate"]
        if not all(k in data for k in required):
            self.send_error_json(400, "Missing required fields")
            return

        conn = get_db()
        c = conn.cursor()
        c.execute('''
            UPDATE holidays SET name = ?, surcharge_rate = ? WHERE date = ?
        ''', (data["name"], int(data["surcharge_rate"]), data["date"]))
        conn.commit()

        if c.rowcount == 0:
            conn.close()
            self.send_error_json(404, "Holiday not found")
            return

        conn.close()
        self.send_json({"success": True, "date": data["date"]})

    def handle_delete_holiday(self, data):
        date = data.get("date")
        if not date:
            self.send_error_json(400, "Missing date")
            return

        conn = get_db()
        c = conn.cursor()
        c.execute('DELETE FROM holidays WHERE date = ?', (date,))
        conn.commit()

        if c.rowcount == 0:
            conn.close()
            self.send_error_json(404, "Holiday not found")
            return

        conn.close()
        self.send_json({"success": True, "date": date})

    def serve_file(self, filename, content_type):
        filepath = os.path.join(BASE_DIR, filename)
        if os.path.exists(filepath):
            with open(filepath, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", len(content))
            self.end_headers()
            self.wfile.write(content)
        else:
            self.send_error_json(404, "Not found")

    def send_json(self, data):
        content = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(content))
        self.end_headers()
        self.wfile.write(content)

    def send_error_json(self, code, message):
        content = json.dumps({"error": code, "message": message}, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(content))
        self.end_headers()
        self.wfile.write(content)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()


if __name__ == "__main__":
    init_db()

    PORT = 8080
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(("127.0.0.1", PORT))
    if result == 0:
        print(f"端口 {PORT} 已被占用，尝试使用端口 8081...")
        PORT = 8081
    sock.close()

    with socketserver.TCPServer(("", PORT), RequestHandler) as httpd:
        print(f"数据库: {DB_PATH}")
        print(f"服务器已启动: http://localhost:{PORT}")
        httpd.serve_forever()
