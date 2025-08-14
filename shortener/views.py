from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.conf import settings
from django.utils import timezone
import qrcode
from io import BytesIO

from .models import ShortURL
from .forms import ShortenForm

BASE_URL = getattr(settings, 'BASE_URL', 'http://127.0.0.1:8000')

def index(request):
    short_url = None
    code = None
    if request.method == "POST":
        form = ShortenForm(request.POST)
        if form.is_valid():
            custom_alias = form.cleaned_data.get('custom_alias')
            obj = form.save(commit=False)
            if custom_alias:
                obj.code = custom_alias
            obj.save()
            short_url = f"{BASE_URL}/{obj.code}"
            code = obj.code
    else:
        form = ShortenForm()
    return render(request, "shortener/index.html", {"form": form, "short_url": short_url, "code": code})

def redirect_url(request, code):
    url = get_object_or_404(ShortURL, code=code)
    if url.is_expired():
        return render(request, "shortener/expired.html")
    url.clicks += 1
    url.save()
    return redirect(url.long_url)

def stats(request, code):
    url = get_object_or_404(ShortURL, code=code)
    return render(request, "shortener/stats.html", {"url": url, "base_url": BASE_URL})

def qr_code(request, code):
    url = get_object_or_404(ShortURL, code=code)
    img = qrcode.make(f"{BASE_URL}/{url.code}")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return HttpResponse(buf.getvalue(), content_type="image/png")

# API endpoint
def api_shorten(request):
    if request.method == "POST":
        import json
        data = json.loads(request.body)
        long_url = data.get("url")
        custom_alias = data.get("custom_alias")
        expires_at = data.get("expires_at")

        if not long_url:
            return JsonResponse({"error": "Missing URL"}, status=400)

        obj = ShortURL(long_url=long_url)
        if custom_alias:
            if not custom_alias.isalnum():
                return JsonResponse({"error": "Invalid alias"}, status=400)
            if ShortURL.objects.filter(code=custom_alias).exists():
                return JsonResponse({"error": "Alias taken"}, status=409)
            obj.code = custom_alias
        if expires_at:
            from datetime import datetime
            obj.expires_at = datetime.strptime(expires_at, "%Y-%m-%d")
        obj.save()
        return JsonResponse({"short_url": f"{BASE_URL}/{obj.code}", "code": obj.code}, status=201)
