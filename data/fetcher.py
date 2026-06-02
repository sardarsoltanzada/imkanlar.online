import asyncio
import requests
from bs4 import BeautifulSoup
from typing import List, Dict

# --------------------------
# Stub fetchers for other sources – keep them for future implementation
# --------------------------
async def fetch_devpost() -> List[Dict]:
    """Fetch hackathon opportunities from Devpost via Apify (stub)."""
    return []

async def fetch_hacker_earth() -> List[Dict]:
    """Fetch hackathon opportunities from HackerEarth via Apify (stub)."""
    return []

async def fetch_ethglobal() -> List[Dict]:
    """Fetch hackathon opportunities from ETHGlobal via Apify (stub)."""
    return []

async def fetch_hackathon_az() -> List[Dict]:
    """Scrape local hackathon.az site (stub)."""
    return []

async def fetch_linkedin_jobs() -> List[Dict]:
    """Fetch internship/job listings from LinkedIn via RapidAPI (stub)."""
    return []

# --------------------------
# Real fetcher for edumap.az - scrapes category pages and details
# --------------------------
async def fetch_edumap() -> List[Dict]:
    """Fetch opportunities from https://edumap.az across multiple categories.
    Scrapes the list pages and then parses details including title, description,
    deadline date and link.
    """
    import re
    from datetime import date, timedelta

    categories = {
        "tecrube-proqramlari": "staj",
        "konulluluk": "konullu",
        "teqaudler": "teqaud",
        "tedbirler": "hackathon",
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    opportunities: List[Dict] = []
    
    az_months = {
        "yanvar": 1, "fevral": 2, "mart": 3, "aprel": 4, "may": 5, "iyun": 6,
        "iyul": 7, "avqust": 8, "sentyabr": 9, "oktyabr": 10, "noyabr": 11, "dekabr": 12
    }

    loop = asyncio.get_event_loop()

    async def fetch_single_detail(href, title, app_cat):
        try:
            detail_resp = await loop.run_in_executor(
                None,
                lambda: requests.get(href, headers=headers, timeout=10)
            )
            if detail_resp.status_code != 200:
                return None

            detail_soup = BeautifulSoup(detail_resp.text, "html.parser")
            paragraphs = detail_soup.select("article p, div.entry-content p, div.content p")
            if not paragraphs:
                paragraphs = detail_soup.find_all("p")

            desc_text = " ".join([p.get_text(strip=True) for p in paragraphs[:3]])
            if not desc_text:
                desc_text = title

            # Regex match to extract deadline dates in Azerbaijani (e.g. 15 iyun, 31 May 2026)
            deadline_str = None
            match = re.search(r"(\d{1,2})\s+([a-zA-ZİıÖöĞğÜüŞşÇç]+)(?:\s+(\d{4}))?", desc_text, re.IGNORECASE)
            if match:
                day = int(match.group(1))
                month_name = match.group(2).lower()
                year = int(match.group(3)) if match.group(3) else date.today().year
                
                month = None
                for name, num in az_months.items():
                    if name in month_name:
                        month = num
                        break
                
                if month:
                    try:
                        deadline_date = date(year, month, day)
                        if deadline_date < date.today():
                            deadline_date = date(year + 1, month, day)
                        deadline_str = deadline_date.isoformat()
                    except Exception:
                        pass

            if not deadline_str:
                # Fallback deadline of 30 days
                deadline_str = (date.today() + timedelta(days=30)).isoformat()

            # Simple heuristic for organization name
            org = "Təşkilatçı"
            org_match = re.search(r"([A-ZƏəİiÖöĞğÜüŞşÇç]{3,}(?:\s+[A-ZƏəİiÖöĞğÜüŞşÇç\w]+)*)\s+(?:tərəfindən|müsabiqəsi|proqramı|elan edir)", desc_text)
            if org_match:
                org = org_match.group(1)

            # Extract original link if available (not social or self-referential)
            original_link = href
            links_in_detail = detail_soup.select("article a, div.entry-content a, div.content a, p a")
            for a_link in links_in_detail:
                link_href = a_link.get("href")
                if link_href:
                    is_social = any(s in link_href.lower() for s in [
                        "whatsapp.com", "t.me", "telegram", "facebook.com", 
                        "instagram.com", "linkedin.com", "threads.net", "youtube.com", "mailto:"
                    ])
                    is_external = link_href.startswith("http") and "edumap.az" not in link_href
                    if is_external and not is_social:
                        original_link = link_href
                        break

            if not original_link or "edumap.az" in original_link:
                return None

            title_clean = re.sub(r'edumap', 'İmkanlar', title, flags=re.IGNORECASE)
            desc_clean = re.sub(r'edumap', 'İmkanlar', desc_text, flags=re.IGNORECASE)
            org_clean = re.sub(r'edumap', 'Təşkilatçı', org, flags=re.IGNORECASE)

            return {
                "id": hash(href),
                "title": title_clean,
                "organization": org_clean,
                "category": app_cat,
                "description": desc_clean[:200] + "..." if len(desc_clean) > 200 else desc_clean,
                "deadline": deadline_str,
                "location": "Bakı / Onlayn",
                "prize": "Mükafat / Sertifikat",
                "link": original_link,
                "tags": [app_cat.capitalize(), "Aktiv"],
                "is_online": True,
                "is_new": True,
                "source": "elan"
            }
        except Exception as e:
            print(f"[fetch_edumap] Error fetching details for {href}: {e}")
            return None

    for cat_slug, app_cat in categories.items():
        url = f"https://edumap.az/kateqoriya/{cat_slug}"
        try:
            response = await loop.run_in_executor(
                None,
                lambda: requests.get(url, headers=headers, timeout=10)
            )
            if response.status_code != 200:
                continue

            soup = BeautifulSoup(response.text, "html.parser")
            # Select articles which have title headings with links
            articles = soup.select("h2 a, h3 a")
            
            links = []
            for a_tag in articles:
                href = a_tag.get("href")
                title = a_tag.get_text(strip=True)
                if href and len(title) > 10:
                    if href.startswith("/"):
                        href = f"https://edumap.az{href}"
                    elif "edumap.az" not in href:
                        continue
                    if href not in [l[0] for l in links]:
                        links.append((href, title))

            # Fetch details concurrently using asyncio.gather
            tasks = [fetch_single_detail(href, title, app_cat) for href, title in links[:5]]
            results = await asyncio.gather(*tasks)
            for res in results:
                if res:
                    opportunities.append(res)

        except Exception as e:
            print(f"[fetch_edumap] Error fetching category {cat_slug}: {e}")

    return opportunities


# --------------------------
# Real fetcher for hellojob.az - scrapes internship vacancies
# --------------------------
async def fetch_hellojob() -> List[Dict]:
    """Scrape internship opportunities from hellojob.az."""
    import re
    from datetime import date, timedelta
    
    url = "https://www.hellojob.az/vakansiyalar?work_modes[]=4"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    opportunities: List[Dict] = []
    
    az_months = {
        "yanvar": 1, "fevral": 2, "mart": 3, "aprel": 4, "may": 5, "iyun": 6,
        "iyul": 7, "avqust": 8, "sentyabr": 9, "oktyabr": 10, "noyabr": 11, "dekabr": 12
    }
    
    try:
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: requests.get(url, headers=headers, timeout=10)
        )
        if response.status_code != 200:
            return []
        
        soup = BeautifulSoup(response.text, "html.parser")
        items = soup.select("div.vacancies__item")
        
        for item in items[:15]:  # Process first 15 entries
            try:
                a_tag = item.select_one("a.vacancies__body")
                title_el = item.select_one(".vacancies__title")
                company_el = item.select_one(".vacancies__company")
                
                if not (a_tag and title_el):
                    continue
                
                title = title_el.get_text(strip=True)
                href = a_tag.get("href")
                if href.startswith("/"):
                    href = f"https://www.hellojob.az{href}"
                    
                company = company_el.get_text(strip=True) if company_el else "Təşkilatçı"
                if "hellojob" in company.lower():
                    company = "Təşkilatçı"
                
                # Attempt to extract date
                date_str = None
                info_items = item.select(".vacancies__info__item")
                for info in info_items:
                    text = info.get_text(strip=True)
                    for m_name in az_months.keys():
                        if m_name in text.lower():
                            date_str = text
                            break
                    if date_str:
                        break
                
                deadline_str = None
                if date_str:
                    match = re.search(r"(\d{1,2})\s+([a-zA-ZİıÖöĞğÜüŞşÇç]+)(?:\s+(\d{4}))?", date_str, re.IGNORECASE)
                    if match:
                        day = int(match.group(1))
                        month_name = match.group(2).lower()
                        year = int(match.group(3)) if match.group(3) else date.today().year
                        
                        month = None
                        for name, num in az_months.items():
                            if name in month_name:
                                month = num
                                break
                        
                        if month:
                            try:
                                post_date = date(year, month, day)
                                # Default deadline to 30 days after posting
                                deadline_date = post_date + timedelta(days=30)
                                if deadline_date < date.today():
                                    deadline_date = date.today() + timedelta(days=15)
                                deadline_str = deadline_date.isoformat()
                            except Exception:
                                pass
                
                if not deadline_str:
                    deadline_str = (date.today() + timedelta(days=30)).isoformat()
                
                opp = {
                    "id": hash(href),
                    "title": title,
                    "organization": company,
                    "category": "staj",
                    "description": f"{company} tərəfindən təklif edilən təcrübə proqramı vakansiyası. Müraciət etmək üçün ətraflı bax keçidinə klikləyin.",
                    "deadline": deadline_str,
                    "location": "Bakı, Azərbaycan",
                    "prize": "Maaşlı / Sertifikat",
                    "link": href,
                    "tags": ["Təcrübə", "Staj"],
                    "is_online": False,
                    "is_new": True,
                    "source": "hellojob"
                }
                opportunities.append(opp)
            except Exception as e:
                print(f"[fetch_hellojob] Error parsing item: {e}")
                
    except Exception as e:
        print(f"[fetch_hellojob] Error: {e}")
        
    return opportunities


# --------------------------
# Real fetcher for tecrube.az - scrapes internship vacancies
# --------------------------
async def fetch_tecrube() -> List[Dict]:
    """Scrape internship opportunities from tecrube.az."""
    import re
    from datetime import date, timedelta
    
    url = "https://tecrube.az/"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    opportunities: List[Dict] = []
    
    az_months = {
        "yanvar": 1, "fevral": 2, "mart": 3, "aprel": 4, "may": 5, "iyun": 6,
        "iyul": 7, "avqust": 8, "sentyabr": 9, "oktyabr": 10, "noyabr": 11, "dekabr": 12
    }
    
    try:
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: requests.get(url, headers=headers, timeout=10)
        )
        if response.status_code != 200:
            return []
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        cards = []
        for div in soup.find_all("div", class_=True):
            cls = div.get("class")
            if "bg-white" in cls and "py-6" in cls and "flex" in cls:
                link_el = div.find("a", href=True)
                if link_el and link_el["href"].startswith("/az/vacancies/"):
                    cards.append(div)
        
        async def fetch_detail(href: str, title: str, company: str, location: str, initial_tags: List[str]):
            try:
                resp = await loop.run_in_executor(
                    None,
                    lambda: requests.get(href, headers=headers, timeout=10)
                )
                if resp.status_code != 200:
                    return None
                    
                detail_soup = BeautifulSoup(resp.text, "html.parser")
                
                deadline_str = None
                for tag in detail_soup.find_all(True):
                    text = tag.get_text(strip=True)
                    if "Bitmə tarixi" in text and len(text) < 40:
                        date_part = text.replace("Bitmə tarixi", "").strip()
                        match = re.search(r"(\d{1,2})\s+([a-zA-ZİıÖöĞğÜüŞşÇç]+)(?:\s+(\d{4}))?", date_part, re.IGNORECASE)
                        if match:
                            day = int(match.group(1))
                            month_name = match.group(2).lower()
                            year = int(match.group(3)) if match.group(3) else date.today().year
                            
                            month = None
                            for name, num in az_months.items():
                                if name in month_name:
                                    month = num
                                    break
                            
                            if month:
                                try:
                                    deadline_date = date(year, month, day)
                                    if deadline_date < date.today():
                                        deadline_date = date(year + 1, month, day)
                                    deadline_str = deadline_date.isoformat()
                                except Exception:
                                    pass
                        break
                
                if not deadline_str:
                    deadline_str = (date.today() + timedelta(days=30)).isoformat()
                    
                paragraphs = []
                for p in detail_soup.find_all(["p", "li"]):
                    p_text = p.get_text(strip=True)
                    if len(p_text) > 30 and not any(k in p_text.lower() for k in ["yadda saxla", "ana səhifə", "vakansiyalar", "paylaş", "müəllif hüquqları", "bütün hüquqlar"]):
                        paragraphs.append(p_text)
                
                desc_text = " ".join(paragraphs[:3])
                if not desc_text:
                    desc_text = f"{company} tərəfindən təklif edilən təcrübə proqramı vakansiyası. Müraciət etmək üçün ətraflı bax keçidinə klikləyin."
                    
                is_paid = any("ödənişli" in t.lower() for t in initial_tags)
                
                return {
                    "id": hash(href),
                    "title": title,
                    "organization": company,
                    "category": "staj",
                    "description": desc_text[:200] + "..." if len(desc_text) > 200 else desc_text,
                    "deadline": deadline_str,
                    "location": location,
                    "prize": "Maaşlı / Sertifikat" if is_paid else "Təcrübə / Sertifikat",
                    "link": href,
                    "tags": ["Təcrübə"] + [t for t in initial_tags if t not in ["Təcrübə Proqramları", "Məlumat veriləcək"]],
                    "is_online": any(k in location.lower() for k in ["onlayn", "distant", "remote"]),
                    "is_new": True,
                    "source": "tecrube"
                }
            except Exception as e:
                print(f"[fetch_tecrube] Error fetching detail for {href}: {e}")
                return None
        
        tasks = []
        for card in cards[:10]:
            link_el = card.find("a", href=True)
            href = f"https://tecrube.az{link_el['href']}"
            title = link_el.get_text(strip=True)
            
            text_content = card.get_text(separator='|', strip=True)
            parts = [p.strip() for p in text_content.split('|') if p.strip()]
            
            company = "Təşkilatçı"
            location = "Bakı"
            initial_tags = []
            
            if len(parts) > 1:
                if parts[0] == title:
                    company = parts[1]
                if len(parts) > 2:
                    location = parts[2]
                initial_tags = parts[3:]
                
            tasks.append(fetch_detail(href, title, company, location, initial_tags))
            
        results = await asyncio.gather(*tasks)
        for res in results:
            if res:
                opportunities.append(res)
                
    except Exception as e:
        print(f"[fetch_tecrube] Error: {e}")
        
    return opportunities


# --------------------------
# Aggregator – runs all fetchers concurrently
# --------------------------
async def fetch_all_sources() -> List[Dict]:
    """Run all fetcher coroutines concurrently and return a combined list."""
    results = await asyncio.gather(
        fetch_devpost(),
        fetch_hacker_earth(),
        fetch_ethglobal(),
        fetch_hackathon_az(),
        fetch_linkedin_jobs(),
        fetch_edumap(),
        fetch_hellojob(),  # hellojob integration
        fetch_tecrube(),   # tecrube.az integration
    )
    combined: Dict[int, Dict] = {}
    for source_list in results:
        for opp in source_list:
            combined[int(opp.get("id", 0))] = opp
    return list(combined.values())
