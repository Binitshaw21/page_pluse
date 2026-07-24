import time
import socket
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from html.parser import HTMLParser

try:
    from bs4 import BeautifulSoup  # type: ignore[import]
    BS4_AVAILABLE = True
except ImportError:
    BeautifulSoup = None
    BS4_AVAILABLE = False

from django.http import JsonResponse  # type: ignore[import]
from django.shortcuts import render, redirect  # type: ignore[import]
from django.contrib.auth import login, logout  # type: ignore[import]
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm  # type: ignore[import]
from django.contrib.auth.decorators import login_required  # type: ignore[import]
from .models import AuditHistory

class SimpleHTMLAuditParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title = None
        self._title_chunks = []
        self.meta_description = None
        self.h1_count = 0
        self.images_missing_alt = 0
        self._text_chunks = []

    def handle_starttag(self, tag, attrs):
        tag_lower = tag.lower()
        if tag_lower == 'title':
            self.in_title = True
        elif tag_lower == 'meta':
            attr_dict = {name.lower(): value for name, value in attrs}
            if attr_dict.get('name', '').lower() == 'description':
                self.meta_description = attr_dict.get('content', '').strip() or None
        elif tag_lower == 'h1':
            self.h1_count += 1
        elif tag_lower == 'img':
            attr_dict = {name.lower(): value for name, value in attrs}
            alt = attr_dict.get('alt')
            if not alt or not alt.strip():
                self.images_missing_alt += 1

    def handle_endtag(self, tag):
        if tag.lower() == 'title':
            self.in_title = False
            self.title = ''.join(self._title_chunks).strip() or None
            self._title_chunks = []

    def handle_data(self, data):
        if self.in_title:
            self._title_chunks.append(data)
        self._text_chunks.append(data)

    def get_text(self, separator=' '):
        return separator.join(self._text_chunks).strip()

# 1. PUBLIC LANDING PAGE (No login required)
def landing_page(request):
    # If the user is already logged in, send them straight to the app dashboard!
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'auditor/landing.html')

# 2. PROTECTED DASHBOARD (Requires login)
@login_required(login_url='/login/')
def dashboard(request):
    return render(request, 'auditor/index.html')

# --- AUTHENTICATION VIEWS ---

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard') # Send to dashboard after signup
    else:
        form = UserCreationForm()
    return render(request, 'auditor/auth.html', {'form': form, 'title': 'Sign Up'})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard') # Send to dashboard after login
    else:
        form = AuthenticationForm()
    return render(request, 'auditor/auth.html', {'form': form, 'title': 'Log In'})

def logout_view(request):
    logout(request)
    return redirect('landing') # Send back to landing page after logout

# --- PROTECTED API ENDPOINTS ---

@login_required(login_url='/login/')
def history_api(request):
    audits = AuditHistory.objects.filter(user=request.user).values(
        'url', 'http_status', 'response_time_seconds', 'title', 'word_count', 'created_at'
    )
    return JsonResponse({'history': list(audits)})

@login_required(login_url='/login/')
def audit_url_api(request):
    url = request.GET.get('url')
    if not url:
        return JsonResponse({"error": "No URL provided."}, status=400)

    parsed_url = urlparse(url)
    if not parsed_url.scheme:
        return JsonResponse({"error": "Invalid URL format. Include http:// or https://"}, status=400)

    try:
        request_obj = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        start_time = time.time()
        with urlopen(request_obj, timeout=10) as response:
            response_time = round(time.time() - start_time, 2)
            content_type = response.headers.get('Content-Type', '')
            if 'text/html' not in content_type:
                return JsonResponse({"error": "Invalid response: Not an HTML page."})
            status_code = response.getcode()
            content = response.read()

        if BS4_AVAILABLE and BeautifulSoup is not None:
            soup = BeautifulSoup(content, 'html.parser')

            title = soup.title.string.strip() if soup.title and soup.title.string else None
            meta_desc_tag = soup.find('meta', attrs={'name': 'description'})
            meta_desc = meta_desc_tag['content'].strip() if meta_desc_tag and meta_desc_tag.has_attr('content') else None
            h1_count = len(soup.find_all('h1'))
            images = soup.find_all('img')
            missing_alt = sum(1 for img in images if not img.get('alt') or img.get('alt').strip() == "")
            text = soup.get_text(separator=' ')
            word_count = len(text.split())
        else:
            parser = SimpleHTMLAuditParser()
            content_text = content.decode('utf-8', errors='replace') if isinstance(content, (bytes, bytearray)) else str(content)
            parser.feed(content_text)
            parser.close()

            title = parser.title
            meta_desc = parser.meta_description
            h1_count = parser.h1_count
            missing_alt = parser.images_missing_alt
            text = parser.get_text()
            word_count = len(text.split())

        # Save to database since user is guaranteed to be logged in
        AuditHistory.objects.create(
            user=request.user,
            url=url,
            http_status=status_code,
            response_time_seconds=response_time,
            title=title,
            word_count=word_count
        )

        return JsonResponse({
            "http_status": status_code,
            "response_time_seconds": response_time,
            "title": title,
            "meta_description": meta_desc,
            "h1_count": h1_count,
            "images_missing_alt": missing_alt,
            "approximate_word_count": word_count
        })

    except HTTPError as e:
        return JsonResponse({"error": f"Failed to fetch URL: HTTP {e.code} {e.reason}"})
    except URLError as e:
        if isinstance(e.reason, socket.timeout):
            return JsonResponse({"error": "The request timed out."})
        return JsonResponse({"error": f"Failed to fetch URL: {e.reason}"})
    except ValueError:
        return JsonResponse({"error": "Invalid URL format. Include http:// or https://"}, status=400)