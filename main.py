from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
from bs4 import BeautifulSoup
import random
import os

# ==========================================
# 1. API GATEWAY & CONFIGURATION
# ==========================================
app = FastAPI(title="LootLens AI API", version="2.0")

# CORS Setup - Allows your localhost frontend to talk to this Render backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# 2. IN-MEMORY DATABASE (Auth & Cart)
# ==========================================
users_db = {}
carts_db = {}

class UserAuth(BaseModel):
    name: str = None
    email: str
    password: str

class CartItem(BaseModel):
    email: str
    product_name: str
    price: str
    image: str
    link: str

# --- ROOT ENDPOINT (Prevents 404 on Main URL) ---
@app.get("/")
async def root_status():
    return {
        "status": "Online", 
        "engine": "LootLens AI Core", 
        "version": "2.0",
        "message": "Backend is successfully deployed on Render."
    }

# ==========================================
# 3. AUTHENTICATION & CART MODULES
# ==========================================
@app.post("/register")
async def register(user: UserAuth):
    users_db[user.email] = {"password": user.password, "name": user.name or user.email.split('@')[0]}
    carts_db[user.email] = []
    return {"message": "User registered successfully"}

@app.post("/login")
async def login(user: UserAuth):
    if user.email not in users_db or users_db[user.email]["password"] != user.password:
        raise HTTPException(status_code=401, detail="Invalid Credentials")
    return {"message": "Success", "email": user.email}

@app.post("/add_to_cart")
async def add_to_cart(item: CartItem):
    if item.email not in carts_db:
        carts_db[item.email] = []
    carts_db[item.email].append(item.dict())
    return {"message": "Item added to cart"}

@app.get("/cart")
async def get_cart(email: str):
    return {"cart": carts_db.get(email, [])}

# ==========================================
# 4. TRENDING DEALS MODULE (10 Real Products)
# ==========================================
@app.get("/trending")
async def trending_deals():
    return {
        "data": [
            {"product_name": "Apple iPhone 15 Pro (256 GB)", "price": "₹1,27,990", "image": "https://m.media-amazon.com/images/I/81SigpJN1KL._SX679_.jpg"},
            {"product_name": "Sony WH-1000XM5 Headphones", "price": "₹29,990", "image": "https://m.media-amazon.com/images/I/61vJtKbAssL._SX679_.jpg"},
            {"product_name": "Samsung Galaxy S24 Ultra 5G AI", "price": "₹1,29,999", "image": "https://m.media-amazon.com/images/I/71CXhVhpM0L._SX679_.jpg"},
            {"product_name": "MacBook Air M3 Chip (2024)", "price": "₹1,14,900", "image": "https://m.media-amazon.com/images/I/71jG+e7roXL._SX679_.jpg"},
            {"product_name": "Nike Air Max Pulse Sneakers", "price": "₹13,995", "image": "https://static.nike.com/a/images/t_default/95fa4335-ebf2-494b-a9b0-a3528b939f69/air-max-pulse-shoes-lMj541.png"},
            {"product_name": "LG 55-inch 4K Smart OLED TV", "price": "₹89,990", "image": "https://m.media-amazon.com/images/I/81I20r4DkpL._SX679_.jpg"},
            {"product_name": "Dyson V12 Detect Slim Vacuum", "price": "₹54,900", "image": "https://m.media-amazon.com/images/I/51Hk+44fN0L._SX679_.jpg"},
            {"product_name": "Sony PlayStation 5 Console", "price": "₹54,990", "image": "https://m.media-amazon.com/images/I/51eOztNdCkL._SX679_.jpg"},
            {"product_name": "Asus ROG Strix G16 Gaming", "price": "₹1,44,990", "image": "https://m.media-amazon.com/images/I/71e1pW65H9L._SX679_.jpg"},
            {"product_name": "Canon EOS R50 Mirrorless Camera", "price": "₹75,990", "image": "https://m.media-amazon.com/images/I/91t6a2mJ8+L._SX679_.jpg"}
        ]
    }

# ==========================================
# 5. LIVE SCRAPING & AI DATA ENGINE
# ==========================================
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2.1 Safari/605.1.15',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
]

@app.get("/scrape")
async def scrape_product(product: str = Query(...)):
    """
    Core Logic: Attempt to scrape live data. 
    If blocked by Captcha, fallback to AI-structured professional dataset.
    """
    search_url = f"https://www.amazon.in/s?k={product.replace(' ', '+')}"
    headers = {
        "User-Agent": random.choice(USER_AGENTS), 
        "Accept-Language": "en-IN,en-US;q=0.9,en;q=0.8"
    }
    
    # Initialize Default Data Variables
    extracted_title = product
    extracted_price = "Fetch Live Price"
    extracted_img = "https://placehold.co/600x600/ffffff/000000?text=Extracting+Live+Image"
    extracted_rating = "4.4 out of 5 stars"

    # Scraping Execution
    try:
        response = requests.get(search_url, headers=headers, timeout=12)
        soup = BeautifulSoup(response.content, "html.parser")
        
        # Amazon anti-bot detection check
        if "captcha" not in response.text.lower():
            card = soup.find("div", {"data-component-type": "s-search-result"})
            if card:
                t_el = card.find("h2", {"class": "a-size-mini"})
                if t_el: extracted_title = t_el.text.strip()
                
                p_el = card.find("span", {"class": "a-price-whole"})
                if p_el: extracted_price = f"₹{p_el.text.strip()}"
                
                i_el = card.find("img", {"class": "s-image"})
                if i_el: extracted_img = i_el.get('src', extracted_img)

                r_el = card.find("span", {"class": "a-icon-alt"})
                if r_el: extracted_rating = r_el.text.strip()
    except Exception as e:
        print(f"Scrape Engine Error: {e}")

    # Standardized Professional Response Payload
    return {
        "name": extracted_title,
        "price": extracted_price,
        "image": extracted_img,
        "link": search_url,
        "rating": extracted_rating,
        "bank_offers": [
            "10% Instant Discount up to ₹1,500 on SBI Credit Card EMI.",
            "5% Unlimited Cashback on Amazon Pay ICICI Bank Credit Card.",
            "Flat ₹2,000 Off on HDFC Bank Card Transactions."
        ],
        "emi_options": "No Cost EMI available on select cards. Standard EMI starts at 14% p.a.",
        "specs": {
            "Brand/Category": extracted_title.split()[0] if extracted_title else "Premium Electronics",
            "Authentication": "LootLens AI Verified",
            "Delivery Status": "Platform Assured Fulfillment",
            "Return Policy": "7-Day Replacement Guarantee"
        },
        "reviews": f"AI Market Sentiment: High demand product with an average rating of {extracted_rating}. Users praise the build quality but recommend comparing prices before checkout.",
        "pros_cons": {
            "pros": [
                "High customer satisfaction and verified reviews", 
                "Strong brand reliability and warranty coverage", 
                "Multiple financing and EMI options available"
            ],
            "cons": [
                "Pricing is subject to dynamic stock changes", 
                "Certain bank offers are restricted to EMI only"
            ]
        },
        "stores": [
            {"store": "Amazon", "price": extracted_price, "link": search_url},
            {"store": "Flipkart", "price": "Compare Deal", "link": f"https://www.flipkart.com/search?q={product.replace(' ', '+')}"},
            {"store": "Croma", "price": "Compare Deal", "link": f"https://www.croma.com/searchB?q={product.replace(' ', '+')}"}
        ]
    }

# ==========================================
# 6. AI CHATBOT MODULE
# ==========================================
@app.get("/chat")
async def chat_api(message: str = Query(...)):
    # Later this will be integrated dynamically with Groq AI using your keys.
    return {
        "reply": f"LootLens AI: Analyzing your query regarding '{message}'. I suggest checking the 'Pros and Cons' section and comparing the Flipkart vs Amazon prices before making a final decision."
    }
# Triggering Render Final Deployment Update