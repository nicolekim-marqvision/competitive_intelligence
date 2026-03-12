"""
CI Atlas API Server — FastAPI
Run: uvicorn api.main:app --reload --port 8000
"""

import os
import json
import logging
from datetime import datetime, timedelta
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from dotenv import load_dotenv

load_dotenv()

from .database import init_db, get_db
from .models import Keyword, Product, NewsItem, AdData, MarketShare, Alert
from . import scraper, advisor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DASHBOARD_PATH = os.path.join(os.path.dirname(__file__), "..", "dashboard")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("CI Atlas API started — DB initialized")
    yield


app = FastAPI(title="CI Atlas API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve dashboard static files
if os.path.exists(DASHBOARD_PATH):
    app.mount("/static", StaticFiles(directory=DASHBOARD_PATH), name="static")


# ─── Pydantic schemas ─────────────────────────────────────────────────────────

class ScrapeRequest(BaseModel):
    keyword: str
    target_brand: str
    competitor: str


class ChatRequest(BaseModel):
    keyword: str
    question: str
    history: Optional[list[dict]] = None


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root():
    index = os.path.join(DASHBOARD_PATH, "index.html")
    if os.path.exists(index):
        return FileResponse(index)
    return HTMLResponse("<h1>CI Atlas API</h1><p>Dashboard not found.</p>")


@app.post("/api/scrape")
async def start_scrape(req: ScrapeRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Start scraping for a keyword. Runs in background."""
    # Upsert keyword record
    kw_record = db.query(Keyword).filter(Keyword.keyword == req.keyword).first()
    if not kw_record:
        kw_record = Keyword(keyword=req.keyword, brand=req.target_brand, competitor=req.competitor)
        db.add(kw_record)
        db.commit()
    else:
        kw_record.brand = req.target_brand
        kw_record.competitor = req.competitor
        db.commit()

    background_tasks.add_task(_do_scrape, req.keyword, req.target_brand, req.competitor)
    return {"status": "started", "keyword": req.keyword, "message": "스크래핑이 시작되었습니다. 30~60초 후 결과를 확인하세요."}


def _do_scrape(keyword: str, target_brand: str, competitor: str):
    """Background scrape task — saves results to DB"""
    from .database import SessionLocal
    db = SessionLocal()
    try:
        result = scraper.run_scrape(keyword, target_brand, competitor)

        # Save products
        for p in result.get("products", []):
            record = Product(
                keyword=keyword,
                brand=p.get("brand") or "",
                title=p.get("title", ""),
                price=p.get("price", 0),
                original_price=p.get("original_price", 0),
                discount_rate=round((1 - p["price"] / p["original_price"]) * 100, 1)
                    if p.get("original_price", 0) > p.get("price", 0) > 0 else 0,
                rating=p.get("rating", 0),
                review_count=p.get("review_count", 0),
                channel=p.get("channel", ""),
                url=p.get("url", ""),
                image_url=p.get("image_url", ""),
                is_ad=p.get("is_ad", 0),
                seller=p.get("seller", ""),
            )
            db.add(record)

        # Save news
        for n in result.get("news", []):
            record = NewsItem(
                keyword=keyword,
                brand=target_brand,
                title=n.get("title", ""),
                description=n.get("description", ""),
                url=n.get("url", ""),
                source=n.get("source", ""),
                pub_date=n.get("pub_date", ""),
                sentiment=n.get("sentiment", "neutral"),
            )
            db.add(record)

        # Save ads
        for i, ad in enumerate(result.get("ads", [])):
            record = AdData(
                keyword=keyword,
                brand=ad.get("brand") or "",
                title=ad.get("title", ""),
                description="",
                url=ad.get("url", ""),
                position=i + 1,
                channel=ad.get("channel", "naver_shopping"),
            )
            db.add(record)

        # Save market share
        for ms in result.get("market_share", []):
            record = MarketShare(
                keyword=keyword,
                brand=ms["brand"],
                share=ms["share"],
                product_count=ms["product_count"],
                avg_price=ms["avg_price"],
                avg_rating=ms["avg_rating"],
                total_reviews=ms["total_reviews"],
                date=ms["date"],
            )
            db.add(record)

        # Save alerts
        for a in result.get("alerts", []):
            record = Alert(
                keyword=keyword,
                brand=a.get("brand", ""),
                alert_type=a.get("alert_type", ""),
                severity=a.get("severity", "low"),
                message=a.get("message", ""),
                detail=a.get("detail", ""),
            )
            db.add(record)

        # Update keyword last_scraped
        kw = db.query(Keyword).filter(Keyword.keyword == keyword).first()
        if kw:
            kw.last_scraped = datetime.utcnow()

        db.commit()
        logger.info(f"Scrape completed for '{keyword}' — {len(result.get('products', []))} products, {len(result.get('news', []))} news")
    except Exception as e:
        logger.error(f"Scrape task error: {e}")
        db.rollback()
    finally:
        db.close()


@app.get("/api/keywords")
def list_keywords(db: Session = Depends(get_db)):
    rows = db.query(Keyword).order_by(Keyword.created_at.desc()).all()
    return [
        {
            "keyword": r.keyword,
            "target_brand": r.brand,
            "competitor": r.competitor,
            "last_scraped": r.last_scraped.isoformat() if r.last_scraped else None,
        }
        for r in rows
    ]


@app.get("/api/summary")
def get_summary(keyword: Optional[str] = None, db: Session = Depends(get_db)):
    """Dashboard summary"""
    kw_query = db.query(Keyword)
    if keyword:
        kw_query = kw_query.filter(Keyword.keyword == keyword)
    keywords = kw_query.all()

    summaries = []
    for kw in keywords:
        products = db.query(Product).filter(Product.keyword == kw.keyword).order_by(Product.scraped_at.desc()).limit(200).all()
        news = db.query(NewsItem).filter(NewsItem.keyword == kw.keyword).order_by(NewsItem.scraped_at.desc()).limit(50).all()
        market_share = db.query(MarketShare).filter(MarketShare.keyword == kw.keyword).order_by(MarketShare.scraped_at.desc()).limit(20).all()
        alerts = db.query(Alert).filter(Alert.keyword == kw.keyword).order_by(Alert.created_at.desc()).limit(10).all()
        ads = db.query(AdData).filter(AdData.keyword == kw.keyword).order_by(AdData.scraped_at.desc()).limit(50).all()

        summaries.append({
            "keyword": kw.keyword,
            "target_brand": kw.brand,
            "competitor": kw.competitor,
            "last_scraped": kw.last_scraped.isoformat() if kw.last_scraped else None,
            "product_count": len(products),
            "news_count": len(news),
            "alert_count": len(alerts),
            "market_share": [
                {"brand": ms.brand, "share": ms.share, "product_count": ms.product_count,
                 "avg_price": ms.avg_price, "avg_rating": ms.avg_rating, "total_reviews": ms.total_reviews}
                for ms in market_share
            ],
            "top_products": [
                {"title": p.title, "brand": p.brand, "price": p.price, "rating": p.rating,
                 "review_count": p.review_count, "is_ad": p.is_ad, "channel": p.channel, "url": p.url}
                for p in products[:20]
            ],
            "recent_news": [
                {"title": n.title, "source": n.source, "pub_date": n.pub_date,
                 "sentiment": n.sentiment, "url": n.url}
                for n in news[:10]
            ],
            "alerts": [
                {"brand": a.brand, "alert_type": a.alert_type, "severity": a.severity,
                 "message": a.message, "created_at": a.created_at.isoformat()}
                for a in alerts
            ],
            "ad_count": len(ads),
            "ads": [
                {"brand": a.brand, "title": a.title, "position": a.position, "channel": a.channel}
                for a in ads[:10]
            ],
            "products": [
                {"title": p.title, "brand": p.brand, "price": p.price, "rating": p.rating,
                 "review_count": p.review_count, "is_ad": p.is_ad}
                for p in products
            ],
            "news": [
                {"title": n.title, "source": n.source, "sentiment": n.sentiment, "url": n.url}
                for n in news
            ],
        })

    return summaries


@app.get("/api/results/{keyword}")
def get_results(keyword: str, db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.keyword == keyword).order_by(Product.scraped_at.desc()).limit(200).all()
    news = db.query(NewsItem).filter(NewsItem.keyword == keyword).order_by(NewsItem.scraped_at.desc()).limit(50).all()
    market_share = db.query(MarketShare).filter(MarketShare.keyword == keyword).order_by(MarketShare.scraped_at.desc()).limit(20).all()
    alerts = db.query(Alert).filter(Alert.keyword == keyword).all()

    return {
        "keyword": keyword,
        "products": [p.__dict__ for p in products],
        "news": [n.__dict__ for n in news],
        "market_share": [ms.__dict__ for ms in market_share],
        "alerts": [a.__dict__ for a in alerts],
    }


@app.get("/api/alerts")
def get_alerts(keyword: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Alert).order_by(Alert.created_at.desc())
    if keyword:
        q = q.filter(Alert.keyword == keyword)
    alerts = q.limit(50).all()
    return [
        {
            "id": a.id, "keyword": a.keyword, "brand": a.brand,
            "alert_type": a.alert_type, "severity": a.severity,
            "message": a.message, "detail": a.detail,
            "is_read": a.is_read, "created_at": a.created_at.isoformat()
        }
        for a in alerts
    ]


@app.post("/api/chat")
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    """Ask GPT a question about the competitive data for a keyword"""
    # Build context from DB
    summaries = get_summary(keyword=req.keyword, db=db)
    db_summary = summaries[0] if summaries else {"keyword": req.keyword, "products": [], "news": [], "market_share": [], "alerts": []}

    answer = advisor.ask(req.question, req.keyword, db_summary, req.history)
    return {"answer": answer, "keyword": req.keyword}


@app.get("/api/health")
def health():
    return {"status": "ok", "time": datetime.utcnow().isoformat()}


@app.get("/api/files")
def list_files():
    """List scraped JSON files"""
    data_dir = os.path.join(os.path.dirname(__file__), "..", "data", "scraped")
    if not os.path.exists(data_dir):
        return []
    files = sorted(os.listdir(data_dir), reverse=True)
    return [{"name": f, "path": f"/data/scraped/{f}"} for f in files if f.endswith(".json")]
