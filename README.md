# ⚡ Page Pulse | Next-Gen URL Auditing SaaS Platform

Page Pulse is an enterprise-grade full-stack web application built with Django that audits any public URL in milliseconds. It provides real-time DOM health, latency metrics, SEO analysis, and cloud audit history tracking within a responsive cyber-neon glassmorphic interface.

---

## 🚀 Features
* **Live DOM & SEO Auditing:** Extracts page titles, meta descriptions, H1 header density, total word counts, and missing image `alt` attributes.
* **Server Latency Tracking:** Measures exact HTTP response times and catches network timeouts or non-HTML documents without crashing.
* **SaaS Authentication Security:** Features a public landing page and restricts dashboard/API access exclusively to authenticated users (`@login_required`).
* **Real-Time Cloud Ledger:** Instantly updates recent activity feeds on the dashboard and auto-polls background inspection logs every 4 seconds.
* **Cyber-Neon Glassmorphic UI:** Built with animated background glowing orbs, frosted glass metric cards, and responsive mobile navigation.

---

## 🛠️ Setup & Local Development

1. **Clone the repository:**
   ```bash
   git clone <your-github-repo-url>
   cd page_pulse
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install django requests beautifulsoup4
   ```

4. **Apply database migrations and start the server:**
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

5. **Open your browser and navigate to:** `http://127.0.0.1:8000/`

---

## 🧪 Testing Suite
The project includes a comprehensive automated test suite utilizing mocked HTTP requests (`unittest.mock.patch`) to test happy paths, network timeouts, non-HTML payloads, database history creation, and unauthenticated access blocking.

Run the test suite:
```bash
python manage.py test
```

---

## 📡 API Contract

**GET `/api/audit`**

Requires authentication. Audits a target URL and returns DOM/SEO metrics while logging the result to the user's database ledger.

**Query Parameters:**
| Parameter | Type   | Required | Description |
|-----------|--------|----------|-------------|
| url       | string | Yes      | The full URL to audit (must include http:// or https://) |

**Success Response (200 OK):**
```json
{
  "http_status": 200,
  "response_time_seconds": 0.42,
  "title": "Example Domain",
  "meta_description": "Example meta description text.",
  "h1_count": 1,
  "images_missing_alt": 0,
  "approximate_word_count": 85
}
```

---

## 🧠 3 Key Design Decisions & Reasoning

1. **Django as the Full-Stack Monolith**
   *Reasoning:* Combining Django’s built-in authentication system, ORM database models, and server-side templating allowed for rapid development of a full SaaS ecosystem (Login, Landing Page, Dashboard, and History) without the CORS complexity or latency overhead of managing a separate frontend backend server.

2. **BeautifulSoup over Regular Expressions for DOM Parsing**
   *Reasoning:* HTML is not a regular language; regex parsing breaks easily on malformed or nested tags. BeautifulSoup constructs a robust DOM tree, allowing reliable, error-resistant traversal when inspecting missing attributes like image alt tags.

3. **Asynchronous UI Polling over WebSockets**
   *Reasoning:* To achieve a real-time activity stream on the history ledger without configuring heavy WebSocket infrastructure (like Django Channels and Redis), the frontend uses lightweight background JavaScript polling (`setInterval`) that silently updates tables without refreshing the page.