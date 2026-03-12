from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime


class Base(DeclarativeBase):
    pass


class Keyword(Base):
    __tablename__ = "keywords"
    id = Column(Integer, primary_key=True)
    keyword = Column(String, unique=True, index=True)
    brand = Column(String)
    competitor = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_scraped = Column(DateTime)


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    keyword = Column(String, index=True)
    brand = Column(String)
    title = Column(String)
    price = Column(Integer)
    original_price = Column(Integer)
    discount_rate = Column(Float)
    rating = Column(Float)
    review_count = Column(Integer)
    sales_rank = Column(Integer)
    channel = Column(String)  # naver, coupang, etc.
    url = Column(String)
    image_url = Column(String)
    is_ad = Column(Integer, default=0)
    seller = Column(String)
    scraped_at = Column(DateTime, default=datetime.utcnow)


class NewsItem(Base):
    __tablename__ = "news"
    id = Column(Integer, primary_key=True)
    keyword = Column(String, index=True)
    brand = Column(String)
    title = Column(String)
    description = Column(Text)
    url = Column(String)
    source = Column(String)
    pub_date = Column(String)
    sentiment = Column(String)  # positive, neutral, negative
    scraped_at = Column(DateTime, default=datetime.utcnow)


class AdData(Base):
    __tablename__ = "ads"
    id = Column(Integer, primary_key=True)
    keyword = Column(String, index=True)
    brand = Column(String)
    title = Column(String)
    description = Column(Text)
    url = Column(String)
    position = Column(Integer)
    channel = Column(String)  # naver_search, naver_shopping, google
    scraped_at = Column(DateTime, default=datetime.utcnow)


class MarketShare(Base):
    __tablename__ = "market_share"
    id = Column(Integer, primary_key=True)
    keyword = Column(String, index=True)
    brand = Column(String)
    share = Column(Float)
    product_count = Column(Integer)
    avg_price = Column(Float)
    avg_rating = Column(Float)
    total_reviews = Column(Integer)
    date = Column(String)
    scraped_at = Column(DateTime, default=datetime.utcnow)


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True)
    keyword = Column(String, index=True)
    brand = Column(String)
    alert_type = Column(String)  # price_drop, new_product, ad_surge, rank_change
    severity = Column(String)   # high, medium, low
    message = Column(Text)
    detail = Column(Text)
    is_read = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
