from dotenv import load_dotenv, find_dotenv
import config as cfg
# Developer mode (allows env variables in desktop)
if cfg.develop == True:
    load_dotenv(find_dotenv(), override=False)

# load_dotenv(find_dotenv(), override=False)
# import config as cfg

from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, Response, PlainTextResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exception_handlers import http_exception_handler
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from datetime import datetime, time, timedelta
from time import monotonic
from zoneinfo import ZoneInfo
import requests, os

from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession

# Start server: uvicorn main:app --reload

app = FastAPI(title="Krupam's Portfolio")#, lifespan=lifespan)

# Open Parent dir
BASE_DIR = Path(__file__).resolve().parent

STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
FONTS_DIR = STATIC_DIR / "fonts"

# Static and Templates
templates = Jinja2Templates(directory=TEMPLATES_DIR)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_hackatime_cache = {}

# Immich Cache
_gallery_cache = {
    "expires": 0,
    "asset_ids": []
}

# Uptimerobot cache
_uptime_cache = {
    "expires": 0,
    "services": None
}

_github_cache = {
    "expires": 0,
    "events": None
}

_proxmox_cache = {
    "expires": 0,
    "stats": None
}

# For any http error, send them to a specific error page
@app.exception_handler(StarletteHTTPException)
async def not_found(request: Request, exc: StarletteHTTPException):
    # HTTP Errors
    if exc.status_code == 404:
        return templates.TemplateResponse(request, "404.html", {"request": request, "title": "404", "detail": exc.detail}, exc.status_code)
    
    return await http_exception_handler(request, exc)

@app.get("/", response_class=HTMLResponse)
def root(request: Request):
    uptime = get_uptime_status()
    github = get_latest_github_event()
    return templates.TemplateResponse(request, "home.html", {"request": request, **get_hackatime(), "uptime": uptime, "github": github})

@app.get("/robots.txt", response_class=PlainTextResponse, include_in_schema=False)
def robots_txt():
    return """\
User-agent: *

Allow: /
Allow: /mates
Allow: /gis
Allow: /field
Allow: /extracurriculars
Allow: /services
Allow: /homelab
Allow: /website
Allow: /work
Allow: /volunteer
Allow: /research
Allow: /band
Allow: /theater
Allow: /contact

Disallow: /api/
Disallow: /hackatime/

"""

@app.get("/mates", response_class=HTMLResponse)
def mates(request: Request):
    return templates.TemplateResponse(request, "mates.html", {"request": request, "active_page": "mates"})

@app.get("/gis", response_class=HTMLResponse)
def gis(request: Request):
    return templates.TemplateResponse(request, "gis.html", {"request": request, "active_page": "gis"})

@app.get("/field", response_class=HTMLResponse)
def field(request: Request):
    return templates.TemplateResponse(request, "field.html", {"request": request, "active_page": "field"})

@app.get("/extracurriculars", response_class=HTMLResponse)
def extracurriculars(request: Request):
    return templates.TemplateResponse(request, "clubs.html", {"request": request, "active_page": "clubs"})

@app.get("/services", response_class=HTMLResponse)
def services(request: Request):
    return templates.TemplateResponse(request, "services.html", {"request": request, "active_page": "services"})

@app.get("/homelab", response_class=HTMLResponse)
def homelab(request: Request):
    return templates.TemplateResponse(request, "homelab.html", {"request": request, "active_page": "homelab"})

@app.get("/specs", response_class=HTMLResponse)
def specs(request: Request):
    return templates.TemplateResponse(request, "specs.html", {"request": request, "active_page": "specs"})

@app.get("/website", response_class=HTMLResponse)
def website(request: Request):
    return templates.TemplateResponse(request, "website.html", {"request": request, "active_page": "website"})

@app.get("/work", response_class=HTMLResponse)
def work(request: Request):
    return templates.TemplateResponse(request, "work.html", {"request": request, "active_page": "work"})

@app.get("/hackclub", response_class=HTMLResponse)
def hackclub(request: Request):
    return templates.TemplateResponse(request, "hackclub.html", {"request": request, "active_page": "hackclub"})

@app.get("/volunteer", response_class=HTMLResponse)
def volunteer(request: Request):
    return templates.TemplateResponse(request, "volunteer.html", {"request": request, "active_page": "volunteer"})

@app.get("/research", response_class=HTMLResponse)
def research(request: Request):
    return templates.TemplateResponse(request, "research.html", {"request": request, "active_page": "research"})

@app.get("/band", response_class=HTMLResponse)
def band(request: Request):
    return templates.TemplateResponse(request, "band.html", {"request": request, "active_page": "band"})

@app.get("/theater", response_class=HTMLResponse)
def theater(request: Request):
    return templates.TemplateResponse(request, "theater.html", {"request": request, "active_page": "theater"})

@app.get("/reflection", response_class=HTMLResponse)
def reflection(request: Request):
    return templates.TemplateResponse(request, "reflection.html", {"request": request, "active_page": "reflection"})

@app.get("/contact", response_class=HTMLResponse)
def contact(request: Request):
    return templates.TemplateResponse(request, "contact.html", {"request": request, "active_page": "contact"})

# --- Hackatime --- 

# @app.get("/hackatime/id")
# def get_id(request: Request):
#     headers = {"Accept": "application/json", "Authorization": f"Bearer {cfg.hackatime_token.strip()}"}
#     response = requests.get(f"https://{cfg.hackatime_host}/api/hackatime/v1/users/{cfg.hackatime_email}", headers=headers)
#     response.raise_for_status()
#     id = response.json()
#     return id

# @app.get("/hackatime/today")
# def today_summary(request: Request):
#     headers = {"Accept": "application/json", "Authorization": f"Bearer {cfg.hackatime_token.strip()}"}
#     response = requests.get(f"https://{cfg.hackatime_host}/api/hackatime/v1/users/{cfg.hackatime_id}/statusbar/today", headers=headers)
#     response.raise_for_status()
#     return response.json()

# @app.get("/hackatime/week")
# def week_summary(request: Request):
#     headers = {"Accept": "application/json", "Authorization": f"Bearer {cfg.hackatime_token.strip()}"}
#     response = requests.get(f"https://{cfg.hackatime_host}/api/hackatime/v1/users/current/stats/last_7_days", headers=headers)
#     response.raise_for_status()
#     return response.json()

# @app.get("/hackatime/stats")
# def total_code_time(request: Request):
#     headers = {"Accept": "application/json", "Authorization": f"Bearer {cfg.hackatime_token.strip()}"}
#     response = requests.get(f"https://{cfg.hackatime_host}/api/v1/users/{cfg.hackatime_id}/stats", headers=headers)
#     response.raise_for_status()
#     return response.json()

def hackatime_get(key, path, ttl=300):
    entry = _hackatime_cache.setdefault(key, {"expires": 0, "data": None})

    if monotonic() < entry["expires"]:
        return entry["data"]

    entry["expires"] = monotonic() + 30

    try: 
        response = requests.get(f"https://{cfg.hackatime_host}{path}", headers={"Accept": "application/json", "Authorization": f"Bearer {cfg.hackatime_token.strip()}"}, timeout=5)
        response.raise_for_status()

        data = response.json().get("data")
    except (requests.RequestException, ValueError, AttributeError):
        return entry["data"]

    if data is None:
        return entry["data"]

    entry["data"] = data
    entry["expires"] = monotonic() + ttl
    return data

def get_hackatime():
    return {
        "today": hackatime_get("today", f"/api/hackatime/v1/users/{cfg.hackatime_id}/statusbar/today", ttl=60),
        "week": hackatime_get("week", f"/api/hackatime/v1/users/current/stats/last_7_days", ttl=300),
        "all": hackatime_get("all", f"/api/v1/users/{cfg.hackatime_id}/stats", ttl=900)
    }


# --- Google API for calender ---
@app.get("/api/calendar-status", include_in_schema=False)
def calendar_status():
    headers = {"Cache-Control": "no-store"}

    try:
        calendar_id = cfg.google_calendar_id
        timezone = ZoneInfo(cfg.calendar_timezone)

        today = datetime.now(timezone).date()
        start = datetime.combine(today, time.min, tzinfo=timezone)
        end = datetime.combine(today + timedelta(days=1), time.min, tzinfo=timezone)

        credentials = (service_account.Credentials.from_service_account_file( BASE_DIR / "google-calendar.json", scopes=["https://www.googleapis.com/auth/calendar.events.freebusy"]))

        with AuthorizedSession(credentials) as session:
            response = session.post(
                "https://www.googleapis.com/calendar/v3/freeBusy",
                json={
                    "timeMin": start.isoformat(),
                    "timeMax": end.isoformat(),
                    "timeZone": str(timezone),
                    "items": [{"id": calendar_id}]
                },
                timeout=10,
            )
            response.raise_for_status()
            result = response.json()

        calendar = result.get("calendars", {}).get(calendar_id)

        if (not isinstance(calendar, dict) or calendar.get("errors") or not isinstance(calendar.get("busy"), list)):
            print("calendar availablity cannot be read")
            return JSONResponse({"has_plans": None}, status_code=503, headers=headers)
            

        return JSONResponse(
            {
                "date": today.isoformat(),
                "has_plans": bool(calendar["busy"]),
            },
            headers=headers
        )

    except Exception:
        print("Calendar status lookup failed.")
        return JSONResponse(
            {"has_plans": None},
            status_code=503,
            headers=headers
        )

# ---Immich Background---
# Get asset ids
def get_gallery_asset_ids():
    if monotonic() < _gallery_cache["expires"]:
        return _gallery_cache["asset_ids"]

    try:
        response = requests.post(
            f"{cfg.immich_url}/api/search/metadata",
            headers={"x-api-key": cfg.immich_api_key.strip(),},
            json={
                "albumIds": [cfg.immich_album_id],
                "type": "IMAGE",
                #"size": 100,
                "withExif": False,
                "withPeople": False,
            },
            timeout=10,
        )

        response.raise_for_status()
        data = response.json()

        assets = data["assets"]["items"]
        if not isinstance(assets, list):
            raise ValueError("Unexpected asset list.")

        asset_ids = [
            asset["id"]
            for asset in assets
            if asset.get("type") == "IMAGE"
        ]

        _gallery_cache["asset_ids"] = asset_ids
        _gallery_cache["expires"] = monotonic() + 86400 # 24hrs

        return asset_ids

    except requests.HTTPError as exc:
        raise HTTPException(status_code=503, detail=(f"Immich photo search failed: HTTP {exc.response.status_code}"))

    except requests.RequestException:
        raise HTTPException(status_code=503, detail="Could not connect to Immich.")

    except (ValueError, KeyError, TypeError):
        raise HTTPException(status_code=503, detail="Immich returned an unexpected photo-search response.")

@app.get("/api/gallery", include_in_schema=False)
def gallery_photos():
    return {
        "photos": [
            {"url": f"/api/gallery/{asset_id}/images"}
            for asset_id in get_gallery_asset_ids()
        ]
    }

# Do not public requiest images
@app.get("/api/gallery/{asset_id}/images", include_in_schema=False)
def gallery_image(asset_id: str):
    if asset_id not in get_gallery_asset_ids():
        raise HTTPException(status_code=404, detail="Photo not Found.")

    try:
        response = requests.get(
            f"{cfg.immich_url}/api/assets/{asset_id}/thumbnail",
            headers={
                "x-api-key": cfg.immich_api_key,
            },
            timeout=15,
        )
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "").split(";")[0].lower()
        if not content_type.startswith("image/"):
            raise ValueError("Unexpected image response.")

        return Response(content=response.content, media_type=content_type, headers={"Cache-Control": "public, max-age=86400"})

    except (requests.RequestException, ValueError, KeyError):
        raise HTTPException(status_code=503, detail="Photo is currently unavailable.")

# Homelab status api

# Count the statuses in the monitors
def count_statuses(monitors):
    names = {
        "UP": "up",
        "LOOKS_DOWN": "looks_down",
        "DOWN": "down",
        "PAUSED": "paused",
        "STARTED": "pending"
    }
    counts = {"up": 0, "looks_down": 0, "down": 0, "paused": 0, "pending": 0, "unknown": 0}

    for monitor in monitors:
        key = names.get(str(monitor.get("status", "")).upper(), "unknown")
        counts[key] +=1

    return counts

def get_uptime_status():
    if monotonic() < _uptime_cache["expires"]:
        if monotonic() < _uptime_cache["expires"]:
            return _uptime_cache["services"]

    # Back off after a failure (cuz rate limit)
    _uptime_cache["expires"] = monotonic() + 60

    try:
        response = requests.get("https://api.uptimerobot.com/v3/monitors", headers={"Authorization": f"Bearer {cfg.uptimerobot_api_key}"}, params={"limit": 100}, timeout=5)
        response.raise_for_status()
        
        monitors = response.json()["data"]
        
    except (requests.RequestException, ValueError, KeyError):
        return _uptime_cache["services"]  # last good result, or None

    counts = count_statuses(monitors)
    checked = counts["up"] + counts["looks_down"] + counts["down"]

    result = {
        "total": len(monitors),
        **counts,
        "percent_down": round(counts["down"] / checked * 100, 1) if checked else None,
    }

    _uptime_cache["services"] = result
    _uptime_cache["expires"] = monotonic() + 60 # 1m

    print(result)
    return result

# docs version
@app.get("/api/homelab/status", include_in_schema=False)
def homelab_status_api():
    status = get_uptime_status()
    if status is None:
        return JSONResponse({"detail": "Status temporarily unavailable"}, status_code=503)
    return status

#--- Github Rest API ---
git_events = {
    "WatchEvent": "Starred",
    "ForkEvent": "Forked",
    "ReleaseEvent": "Published a release in",
    "IssueCommentEvent": "Commented on an issue in",
    "PullRequestReviewEvent": "Reviewed a pull request in",
}

def describe_git_event(event):
    kind = event.get("type")
    payload = event.get("payload", {})
    repo = event.get("repo", {}).get("name", "")
    text = None
    if kind == "PushEvent":
        branch = payload.get("ref", "").removeprefix("refs/heads/")
        text = f"Pushed to {branch} in"
    elif kind == "PullRequestEvent":
        text = f"{payload.get('action', 'updated').capitalize()} a pull request in"
    elif kind == "IssuesEvent":
        text = f"{payload.get('action', 'updated').capitalize()} an issue in"
    elif kind == "CreateEvent":
        text = f"Created a {payload.get('ref_type', 'ref')} in"
    elif kind in git_events:
        text = git_events[kind]
    else:
        return None

    return {
        "text": text,
        "repo": repo,
        "url": f"https://github.com/{repo}",
        "when": event.get("created_at", "")
    }

def time_ago(iso):
    try:
        then = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return ""
    secs = int((datetime.now(then.tzinfo) - then).total_seconds())
    if secs < 3600:
        return f"{max(secs // 60, 1)}m ago"
    if secs < 86400:
        return f"{secs // 3600}h ago"
    return f"{secs // 86400}d ago"

@app.get("/api/github/latest")
def get_latest_github_event():
    if monotonic() < _github_cache["expires"]:
        return _github_cache["events"]

    _github_cache["expires"] = monotonic() + 60 # backoff if failure

    try:
        response = requests.get(f"https://api.github.com/users/{cfg.github_user}/events/public", timeout=5)
        response.raise_for_status()
        record = response.json()
    except (requests.RequestException, ValueError):
        return _github_cache["events"]

    items = [item for item in map(describe_git_event, record) if item][:5]
    for item in items: 
        item["ago"] = time_ago(item["when"])

    _github_cache["events"] = items
    _github_cache["expires"] = monotonic() + 300
    return items

# Proxmox Rest API\
@app.get("/api/proxmox/latest")
def get_proxmox_stats():
    if monotonic() < _proxmox_cache["expires"]:
        return _proxmox_cache["stats"]

    _proxmox_cache["expires"] = monotonic() + 60
    
    try:
        print(f"url: {cfg.proxmox_url}")
        response = requests.get(f"{cfg.proxmox_url.rstrip('/')}/api2/json/cluster/resources", headers={"Accept": "application/json", "Authorization": f"PVEAPIToken={cfg.proxmox_token_id}={cfg.proxmox_secret.strip()}"}, verify=cfg.proxmox_ca, timeout=5,) # turn verify on later: verify=cfg.proxmox_ca or True
        response.raise_for_status()
        resources = response.json()["data"]
    except (requests.RequestException, ValueError) as e:
        print(e)
        return _proxmox_cache["stats"]

    _proxmox_cache["stats"] = resources
    _proxmox_cache["expires"] = monotonic() + 120
    return resources

@app.get("/test")
def test_stats():
    resources = [
  {
    "status": "running",
    "diskread": 745609728,
    "tags": "community-script",
    "node": "pve",
    "uptime": 504700,
    "name": "haos-17.0",
    "maxmem": 4294967296,
    "mem": 3128598528,
    "vmid": 100,
    "template": 0,
    "maxcpu": 2,
    "netout": 16440082298,
    "type": "qemu",
    "id": "qemu/100",
    "maxdisk": 34359738368,
    "memhost": 2726387712,
    "cpu": 0.0147472658649777,
    "netin": 51159212981,
    "disk": 0,
    "diskwrite": 4931796992
  },
  {
    "node": "pve",
    "status": "running",
    "diskread": 2957567876272,
    "name": "OMV",
    "uptime": 504698,
    "maxmem": 4294967296,
    "mem": 3936763904,
    "maxcpu": 2,
    "vmid": 101,
    "template": 0,
    "netout": 2949970079341,
    "id": "qemu/101",
    "type": "qemu",
    "netin": 58380463130,
    "maxdisk": 34359738368,
    "cpu": 0.00540733081715848,
    "memhost": 4336422912,
    "disk": 0,
    "diskwrite": 117830656000
  },
  {
    "status": "running",
    "diskread": 15027609600,
    "tags": "adblock;community-script",
    "node": "pve",
    "name": "pihole",
    "uptime": 504651,
    "maxmem": 536870912,
    "mem": 31481856,
    "vmid": 102,
    "template": 0,
    "maxcpu": 1,
    "netout": 749711,
    "type": "lxc",
    "id": "lxc/102",
    "maxdisk": 4143677440,
    "memhost": 0,
    "cpu": 0.00129390182673205,
    "netin": 567483548,
    "disk": 1082068992,
    "diskwrite": 463568896
  },
  {
    "id": "qemu/103",
    "type": "qemu",
    "netin": 21997499783,
    "memhost": 829915136,
    "cpu": 0.0127809637496473,
    "maxdisk": 21474836480,
    "disk": 0,
    "diskwrite": 10734354432,
    "node": "pve",
    "diskread": 1790273222,
    "status": "running",
    "mem": 1097695232,
    "uptime": 504695,
    "name": "Nginx",
    "maxmem": 2147483648,
    "maxcpu": 1,
    "template": 0,
    "vmid": 103,
    "netout": 4095578274
  },
  {
    "netout": 78269231185,
    "maxcpu": 4,
    "template": 0,
    "vmid": 105,
    "mem": 11753046016,
    "maxmem": 12884901888,
    "name": "portainer",
    "uptime": 504691,
    "node": "pve",
    "diskread": 53198186182,
    "status": "running",
    "diskwrite": 15692255232,
    "disk": 0,
    "netin": 2954848270470,
    "cpu": 0.0262992907925435,
    "memhost": 12282679296,
    "maxdisk": 68719476736,
    "id": "qemu/105",
    "type": "qemu"
  },
  {
    "id": "qemu/106",
    "type": "qemu",
    "netin": 5466785500,
    "maxdisk": 32212254720,
    "memhost": 3404484608,
    "cpu": 0.00933993504781919,
    "disk": 0,
    "diskwrite": 36272357888,
    "node": "pve",
    "status": "running",
    "diskread": 8779835982,
    "name": "websites",
    "uptime": 504688,
    "maxmem": 4194304000,
    "mem": 3837956096,
    "maxcpu": 4,
    "vmid": 106,
    "template": 0,
    "netout": 2198810943
  },
  {
    "cgroup-mode": 2,
    "maxcpu": 8,
    "status": "online",
    "node": "pve",
    "level": "",
    "maxmem": 33427054592,
    "uptime": 504801,
    "mem": 25427976192,
    "disk": 209159225344,
    "type": "node",
    "id": "node/pve",
    "maxdisk": 241928577024,
    "cpu": 0.036129280380487
  },
  {
    "shared": 1,
    "disk": 1034186391552,
    "node": "pve",
    "id": "storage/pve/OMV",
    "storage": "OMV",
    "status": "available",
    "type": "storage",
    "plugintype": "nfs",
    "content": "backup,images,iso",
    "maxdisk": 3936686702592
  },
  {
    "status": "available",
    "storage": "local",
    "type": "storage",
    "id": "storage/pve/local",
    "node": "pve",
    "content": "vztmpl,iso,import,backup,images,rootdir",
    "maxdisk": 241928577024,
    "plugintype": "dir",
    "shared": 0,
    "disk": 209159225344
  },
  {
    "maxdisk": 1308603969536,
    "content": "backup",
    "plugintype": "cifs",
    "type": "storage",
    "status": "available",
    "storage": "PC_HDD",
    "node": "pve",
    "id": "storage/pve/PC_HDD",
    "disk": 675463507968,
    "shared": 1
  },
  {
    "type": "network",
    "status": "ok",
    "node": "pve",
    "id": "network/pve/zone/localnetwork",
    "network-type": "zone",
    "network": "localnetwork"
  }
]


# def calc_stats(request: Request):
#     today = week_summary(request)

# calc_stats(Request)
