"""
CI Atlas Scraper — Naver Shopping API + News API + web fallback
Supported sources: Naver Shopping, Naver News, Google News RSS, Coupang (fallback)
"""

import os
import re
import json
import random
import logging
import asyncio
import hashlib
from datetime import datetime
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

NAVER_CLIENT_ID = os.getenv("NAVER_CLIENT_ID", "")
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET", "")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Cache-Control": "max-age=0",
}


# ─── Naver API helpers ────────────────────────────────────────────────────────

def _naver_headers():
    return {
        **HEADERS,
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET,
    }


def naver_shopping_api(keyword: str, display: int = 100) -> list[dict]:
    """Naver Shopping Search API — requires NAVER_CLIENT_ID / SECRET"""
    if not NAVER_CLIENT_ID:
        return []
    url = "https://openapi.naver.com/v1/search/shop.json"
    params = {"query": keyword, "display": display, "sort": "sim"}
    try:
        r = requests.get(url, headers=_naver_headers(), params=params, timeout=10)
        r.raise_for_status()
        items = r.json().get("items", [])
        results = []
        for item in items:
            results.append({
                "title": re.sub(r"<[^>]+>", "", item.get("title", "")),
                "brand": item.get("brand", ""),
                "maker": item.get("maker", ""),
                "price": int(item.get("lprice", 0) or 0),
                "original_price": int(item.get("hprice", 0) or 0),
                "rating": float(item.get("purchaseCnt", 0) or 0),
                "review_count": int(item.get("reviewCount", 0) or 0),
                "url": item.get("link", ""),
                "image_url": item.get("image", ""),
                "channel": "naver_shopping",
                "is_ad": 0,
                "seller": item.get("mallName", ""),
                "category": item.get("category1", ""),
            })
        return results
    except Exception as e:
        logger.error(f"Naver Shopping API error: {e}")
        return []


def naver_news_api(keyword: str, display: int = 50) -> list[dict]:
    """Naver News Search API — requires NAVER_CLIENT_ID / SECRET"""
    if not NAVER_CLIENT_ID:
        return []
    url = "https://openapi.naver.com/v1/search/news.json"
    params = {"query": keyword, "display": display, "sort": "date"}
    try:
        r = requests.get(url, headers=_naver_headers(), params=params, timeout=10)
        r.raise_for_status()
        items = r.json().get("items", [])
        results = []
        for item in items:
            title = re.sub(r"<[^>]+>", "", item.get("title", ""))
            desc = re.sub(r"<[^>]+>", "", item.get("description", ""))
            results.append({
                "title": title,
                "description": desc,
                "url": item.get("link", ""),
                "source": item.get("originallink", "").split("/")[2] if item.get("originallink") else "",
                "pub_date": item.get("pubDate", ""),
                "sentiment": _simple_sentiment(title + " " + desc),
            })
        return results
    except Exception as e:
        logger.error(f"Naver News API error: {e}")
        return []


# ─── Web scraping fallbacks ───────────────────────────────────────────────────

def coupang_web(keyword: str) -> list[dict]:
    """Fallback: scrape Coupang search results"""
    url = f"https://www.coupang.com/np/search?q={quote_plus(keyword)}&channel=user"
    session = requests.Session()
    session.headers.update({
        **HEADERS,
        "Referer": "https://www.coupang.com/",
    })
    try:
        r = session.get(url, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        results = []
        for item in soup.select("li.search-product")[:40]:
            name_el = item.select_one("div.name")
            price_el = item.select_one("strong.price-value")
            rating_el = item.select_one("em.rating")
            review_el = item.select_one("span.rating-total-count")
            link_el = item.select_one("a.search-product-link")
            ad_el = item.select_one("span.ad-badge-text")
            if not name_el:
                continue
            price_text = price_el.get_text(strip=True).replace(",", "") if price_el else "0"
            price = int(re.sub(r"[^\d]", "", price_text) or 0)
            href = link_el.get("href", "") if link_el else ""
            results.append({
                "title": name_el.get_text(strip=True),
                "brand": "",
                "price": price,
                "original_price": 0,
                "rating": float(rating_el.get_text(strip=True) or 0) if rating_el else 0.0,
                "review_count": int(re.sub(r"[^\d]", "", review_el.get_text()) or 0) if review_el else 0,
                "url": "https://www.coupang.com" + href if href.startswith("/") else href,
                "image_url": "",
                "channel": "coupang",
                "is_ad": 1 if ad_el else 0,
                "seller": "",
            })
        return results
    except Exception as e:
        logger.warning(f"Coupang scrape error: {e}")
        return []


def naver_shopping_web(keyword: str) -> list[dict]:
    """Fallback: scrape Naver Shopping search results"""
    url = f"https://search.shopping.naver.com/search/all?query={quote_plus(keyword)}"
    session = requests.Session()
    session.headers.update(HEADERS)
    try:
        # First visit homepage to get cookies
        session.get("https://www.naver.com/", timeout=10)
        import time; time.sleep(1)
        r = session.get(url, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        results = []

        for item in soup.select("div.product_item__MDtDF, li[class*='product_item']")[:30]:
            title_el = item.select_one("a.product_link__TrAac, a[class*='product_link']")
            price_el = item.select_one("span.price_num__S2p_v, em[class*='price_num']")
            brand_el = item.select_one("span.product_brand__qUlWb, a[class*='product_brand']")
            rating_el = item.select_one("span.product_star_rating__c1MlH")
            review_el = item.select_one("span[class*='product_etc'] em, span[class*='review_count']")
            ad_el = item.select_one("span[class*='ad'], em[class*='ad_badge']")

            if not title_el:
                continue

            price_text = price_el.get_text(strip=True).replace(",", "").replace("원", "") if price_el else "0"
            price = int(re.sub(r"[^\d]", "", price_text) or 0)

            results.append({
                "title": title_el.get_text(strip=True),
                "brand": brand_el.get_text(strip=True) if brand_el else "",
                "price": price,
                "original_price": 0,
                "rating": float(rating_el.get_text(strip=True) or 0) if rating_el else 0.0,
                "review_count": int(re.sub(r"[^\d]", "", review_el.get_text()) or 0) if review_el else 0,
                "url": "https://search.shopping.naver.com" + title_el.get("href", "") if title_el.get("href", "").startswith("/") else title_el.get("href", ""),
                "image_url": "",
                "channel": "naver_shopping",
                "is_ad": 1 if ad_el else 0,
                "seller": "",
            })
        return results
    except Exception as e:
        logger.warning(f"Naver Shopping web scrape fallback error: {e}")
        return []


def google_news_rss(keyword: str) -> list[dict]:
    """Free: Google News RSS (no key required)"""
    url = f"https://news.google.com/rss/search?q={quote_plus(keyword)}&hl=ko&gl=KR&ceid=KR:ko"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.content, "xml")
        results = []
        for item in soup.find_all("item")[:30]:
            title = item.find("title").get_text() if item.find("title") else ""
            desc_raw = item.find("description").get_text() if item.find("description") else ""
            desc = re.sub(r"<[^>]+>", "", desc_raw)
            source_el = item.find("source")
            results.append({
                "title": title,
                "description": desc[:300],
                "url": item.find("link").get_text() if item.find("link") else "",
                "source": source_el.get_text() if source_el else "Google News",
                "pub_date": item.find("pubDate").get_text() if item.find("pubDate") else "",
                "sentiment": _simple_sentiment(title + " " + desc),
            })
        return results
    except Exception as e:
        logger.warning(f"Google News RSS error: {e}")
        return []


# ─── Market share calculation ─────────────────────────────────────────────────

def calc_market_share(products: list[dict], target_brands: list[str]) -> list[dict]:
    """Calculate market share from product listings"""
    brand_data: dict[str, dict] = {}
    total = len(products)
    if total == 0:
        return []

    for p in products:
        brand = _normalize_brand(p.get("brand", "") or p.get("title", ""), target_brands)
        if brand not in brand_data:
            brand_data[brand] = {"count": 0, "prices": [], "ratings": [], "reviews": 0}
        brand_data[brand]["count"] += 1
        if p.get("price", 0) > 0:
            brand_data[brand]["prices"].append(p["price"])
        if p.get("rating", 0) > 0:
            brand_data[brand]["ratings"].append(p["rating"])
        brand_data[brand]["reviews"] += p.get("review_count", 0)

    results = []
    today = datetime.now().strftime("%Y-%m-%d")
    for brand, data in brand_data.items():
        share = round(data["count"] / total * 100, 1)
        results.append({
            "brand": brand,
            "share": share,
            "product_count": data["count"],
            "avg_price": int(sum(data["prices"]) / len(data["prices"])) if data["prices"] else 0,
            "avg_rating": round(sum(data["ratings"]) / len(data["ratings"]), 1) if data["ratings"] else 0.0,
            "total_reviews": data["reviews"],
            "date": today,
        })
    return sorted(results, key=lambda x: x["share"], reverse=True)


def _normalize_brand(text: str, target_brands: list[str]) -> str:
    text_lower = text.lower()
    for brand in target_brands:
        if brand.lower() in text_lower:
            return brand
    return "기타"


# ─── Alert generation ─────────────────────────────────────────────────────────

def generate_alerts(keyword: str, products: list[dict], news: list[dict], target_brand: str, competitor: str) -> list[dict]:
    alerts = []

    # price drop alert
    comp_products = [p for p in products if competitor.lower() in (p.get("brand", "") + p.get("title", "")).lower()]
    if comp_products:
        prices = [p["price"] for p in comp_products if p.get("price", 0) > 0]
        if prices:
            avg = sum(prices) / len(prices)
            low = min(prices)
            if low < avg * 0.85:
                alerts.append({
                    "brand": competitor, "alert_type": "price_drop", "severity": "high",
                    "message": f"{competitor} 최저가 {low:,}원 — 평균 대비 {int((1-low/avg)*100)}% 할인",
                    "detail": f"검색어: {keyword}, 제품 {len(comp_products)}개 탐지"
                })

    # ad surge
    ads = [p for p in products if p.get("is_ad") and competitor.lower() in (p.get("brand", "") + p.get("title", "")).lower()]
    if len(ads) >= 3:
        alerts.append({
            "brand": competitor, "alert_type": "ad_surge", "severity": "medium",
            "message": f"{competitor} 광고 상품 {len(ads)}개 탐지 — 공격적 광고 집행 중",
            "detail": f"검색어: {keyword}"
        })

    # negative news for target / positive news for competitor
    for n in news[:10]:
        if competitor.lower() in n["title"].lower() and n["sentiment"] == "positive":
            alerts.append({
                "brand": competitor, "alert_type": "news", "severity": "low",
                "message": f"긍정 뉴스 감지: {n['title'][:60]}...",
                "detail": n.get("url", "")
            })
            break

    return alerts


# ─── Sentiment ────────────────────────────────────────────────────────────────

POSITIVE_WORDS = ["출시", "성장", "1위", "인기", "호조", "최고", "상승", "확대", "수상", "혁신", "신제품", "강화"]
NEGATIVE_WORDS = ["리콜", "하락", "감소", "적자", "논란", "문제", "부진", "소송", "악화", "위기", "결함"]


def _simple_sentiment(text: str) -> str:
    pos = sum(1 for w in POSITIVE_WORDS if w in text)
    neg = sum(1 for w in NEGATIVE_WORDS if w in text)
    if pos > neg:
        return "positive"
    if neg > pos:
        return "negative"
    return "neutral"


# ─── Master scrape function ───────────────────────────────────────────────────

def run_scrape(keyword: str, target_brand: str, competitor: str) -> dict:
    """
    Run full scrape for a keyword.
    Returns dict with products, news, market_share, alerts.
    """
    logger.info(f"Scraping: keyword={keyword}, brand={target_brand}, competitor={competitor}")

    # 1. Products — try Naver API → Naver web → Coupang
    products = naver_shopping_api(keyword)
    if not products:
        logger.info("Naver API not available, falling back to Naver web scrape")
        products = naver_shopping_web(keyword)
    if not products:
        logger.info("Naver web failed, trying Coupang")
        products = coupang_web(keyword)

    # 2. News
    news = naver_news_api(keyword)
    if not news:
        news = google_news_rss(keyword)

    # 3. Ads (filter is_ad from products + scrape separately)
    ads = [p for p in products if p.get("is_ad")]

    # 4. Market share
    market_share = calc_market_share(products, [target_brand, competitor])

    # 5. Alerts
    alerts = generate_alerts(keyword, products, news, target_brand, competitor)

    # 6. Save raw JSON to data directory
    data_dir = os.path.join(os.path.dirname(__file__), "..", "data", "scraped")
    os.makedirs(data_dir, exist_ok=True)
    safe_kw = re.sub(r"[^\w가-힣]", "_", keyword)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(data_dir, f"{safe_kw}_{ts}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "keyword": keyword,
            "target_brand": target_brand,
            "competitor": competitor,
            "scraped_at": ts,
            "products": products,
            "news": news,
            "ads": ads,
            "market_share": market_share,
            "alerts": alerts,
        }, f, ensure_ascii=False, indent=2)
    logger.info(f"Saved raw data to {out_path}")

    return {
        "products": products,
        "news": news,
        "ads": ads,
        "market_share": market_share,
        "alerts": alerts,
        "file": out_path,
    }
