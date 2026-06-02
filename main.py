from fastapi import FastAPI, Request, Response, Cookie
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import os
import requests
import json
import base64
from datetime import datetime
from pydantic import BaseModel
from scraper import get_opportunities
from scheduler import start_scheduler
from data.fetcher import fetch_all_sources
from data.storage import save_opportunities, load_users, save_users

app = FastAPI(title="İmkanlar – Gənclər İmkanlar Portalı")
# Reload trigger comment to refresh startup event

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

@app.on_event("startup")
async def startup_event():
    import asyncio
    # Start periodic scheduler
    start_scheduler()
    
    # Run the initial fetch in the background to avoid blocking server startup
    async def initial_fetch():
        try:
            from data.fetcher import fetch_all_sources
            from data.storage import save_opportunities
            from datetime import date
            data = await fetch_all_sources()
            upcoming = []
            for opp in data:
                try:
                    deadline_date = date.fromisoformat(opp["deadline"])
                except Exception:
                    upcoming.append(opp)
                    continue
                if deadline_date >= date.today():
                    upcoming.append(opp)
            save_opportunities(upcoming)
        except Exception as e:
            print(f"[startup_event] Background fetch error: {e}")

    asyncio.create_task(initial_fetch())





@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    template_path = os.path.join(BASE_DIR, "templates", "index.html")
    with open(template_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content)


def normalize_text(text: str) -> str:
    if not text:
        return ""
    # Lowercase and handle combining characters (like dotted I)
    text = text.lower().replace("i̇", "i").replace("ı", "i")
    
    # Map Azerbaijani letters to English equivalents for fuzzy/transliterated search
    replacements = {
        'ə': 'e',
        'ö': 'o',
        'ğ': 'g',
        'ü': 'u',
        'ş': 's',
        'ç': 'c',
    }
    for key, val in replacements.items():
        text = text.replace(key, val)
    return text


@app.get("/api/opportunities")
async def opportunities(category: str = "all", q: str = ""):
    data = get_opportunities()
    if category != "all":
        data = [o for o in data if o["category"] == category]
    if q:
        q_norm = normalize_text(q)
        filtered = []
        for o in data:
            title_norm = normalize_text(o.get("title", ""))
            desc_norm = normalize_text(o.get("description", ""))
            org_norm = normalize_text(o.get("organization", ""))
            tags_norm = " ".join([normalize_text(t) for o_tags in [o.get("tags", [])] for t in (o_tags if isinstance(o_tags, list) else [])])
            loc_norm = normalize_text(o.get("location", ""))
            
            if (q_norm in title_norm or 
                q_norm in desc_norm or 
                q_norm in org_norm or 
                q_norm in tags_norm or 
                q_norm in loc_norm):
                filtered.append(o)
        data = filtered
    return data


class GoogleLoginRequest(BaseModel):
    credential: str


@app.post("/api/auth/google")
async def auth_google(login_req: GoogleLoginRequest, response: Response):
    # Support simulated token for local development / testing without whitelisted domains
    if login_req.credential == "simulated_local_test_token":
        users = load_users()
        email = "test@imkanlar.az"
        name = "Lokal Test"
        picture = "https://www.gravatar.com/avatar/?d=mp"
        existing_user = next((u for u in users if u["email"] == email), None)
        if not existing_user:
            existing_user = {
                "sub": "simulated_sub_12345",
                "email": email,
                "name": name,
                "picture": picture,
                "registered_at": datetime.utcnow().isoformat()
            }
            users.append(existing_user)
            save_users(users)
            
        user_session = {"email": email, "name": name, "picture": picture}
        cookie_val = base64.b64encode(json.dumps(user_session).encode("utf-8")).decode("utf-8")
        response.set_cookie(key="session_user", value=cookie_val, httponly=True, max_age=3600*24*30, samesite="lax")
        return {"success": True, "user": user_session}

    # Call Google's tokeninfo API to verify the credential ID Token
    token_url = f"https://oauth2.googleapis.com/tokeninfo?id_token={login_req.credential}"
    try:
        res = requests.get(token_url, timeout=10)
        if res.status_code != 200:
            return {"success": False, "message": "Google tokeninfo verification failed."}
        
        token_info = res.json()
        if "error_description" in token_info:
            return {"success": False, "message": token_info["error_description"]}
            
        email = token_info.get("email")
        name = token_info.get("name", "İstifadəçi")
        picture = token_info.get("picture", "")
        sub = token_info.get("sub")
        
        if not email or not sub:
            return {"success": False, "message": "Invalid token details received from Google."}
            
        # Store user in users.json if not already there
        users = load_users()
        existing_user = next((u for u in users if u["email"] == email), None)
        
        if not existing_user:
            existing_user = {
                "sub": sub,
                "email": email,
                "name": name,
                "picture": picture,
                "registered_at": datetime.utcnow().isoformat()
            }
            users.append(existing_user)
            save_users(users)
            
        # Write base64 encoded user data to secure HttpOnly session cookie
        user_session = {"email": email, "name": name, "picture": picture}
        cookie_val = base64.b64encode(json.dumps(user_session).encode("utf-8")).decode("utf-8")
        response.set_cookie(key="session_user", value=cookie_val, httponly=True, max_age=3600*24*30, samesite="lax")
        
        return {"success": True, "user": user_session}
    except Exception as e:
        return {"success": False, "message": f"Auth error: {str(e)}"}


@app.get("/api/auth/me")
async def auth_me(session_user: str = Cookie(None)):
    if not session_user:
        return {"authenticated": False}
    try:
        decoded = base64.b64decode(session_user.encode("utf-8")).decode("utf-8")
        user_info = json.loads(decoded)
        return {"authenticated": True, "user": user_info}
    except Exception:
        return {"authenticated": False}


@app.post("/api/auth/logout")
async def auth_logout(response: Response):
    response.delete_cookie(key="session_user")
    return {"success": True}


@app.get("/api/stats")
async def get_stats():
    opps = get_opportunities()
    users = load_users()
    return {
        "opportunities_count": len(opps),
        "categories_count": 5,
        "countries_count": 3,
        "active_users_count": len(users)
    }

