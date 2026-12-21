#!/usr/bin/env python3
"""Generate the shared mock dataset used by the backend and the NLU dataset.

Writes restaurants.json, menus.json, users.json and fees.json into data/mock/.
The output is deterministic so it can be committed and diffed.

Usage:
    python scripts/generate_mock_data.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "mock"

FEE_CONFIG = {
    "currency": "INR",
    "delivery_fee": 35,
    "delivery_fee_free_above": 499,
    "platform_fee_pct": 3.0,
    "platform_fee_max": 25,
    "packaging_charge_per_item": 6,
    "gst_pct": 5.0,
    "rain_fee": 0,
    "rounding": "nearest_rupee",
}

# id, name, area, cuisines, rating, rating_count, delivery_min, cost_for_two, veg_only, tags
RESTAURANTS = [
    ("dosa-corner", "Dosa Corner", "Indiranagar", ["South Indian", "Breakfast"], 4.4, 8123, 22, 250, False, ["budget", "tiffin", "bestseller"]),
    ("idli-express", "Idli Express", "Jayanagar", ["South Indian", "Tiffin"], 4.3, 5410, 18, 180, True, ["budget", "tiffin"]),
    ("udupi-sagar", "Udupi Sagar", "Malleshwaram", ["South Indian", "Udupi"], 4.5, 12980, 25, 300, True, ["bestseller", "family"]),
    ("namma-tiffin-room", "Namma Tiffin Room", "Basavanagudi", ["South Indian", "Home Style"], 4.2, 2210, 28, 200, True, ["budget", "tiffin"]),
    ("biryani-bhavan", "Biryani Bhavan", "Koramangala", ["Biryani", "North Indian", "Mughlai"], 4.4, 18320, 32, 450, False, ["bestseller", "spicy"]),
    ("punjabi-tadka", "Punjabi Tadka", "HSR Layout", ["North Indian", "Punjabi"], 4.1, 6540, 34, 400, False, ["family", "spicy"]),
    ("wok-and-roll", "Wok & Roll", "Indiranagar", ["Chinese", "Asian"], 4.0, 3980, 30, 350, False, ["spicy", "late-night"]),
    ("pizza-piazza", "Pizza Piazza", "Koramangala", ["Italian", "Pizza", "Fast Food"], 4.2, 9840, 26, 500, False, ["family", "bestseller"]),
    ("chaat-gali", "Chaat Gali", "Jayanagar", ["Street Food", "Snacks"], 4.1, 4310, 20, 150, True, ["budget", "evening"]),
    ("thali-house", "Thali House", "Banashankari", ["North Indian", "Thali", "Home Style"], 4.3, 7820, 29, 300, True, ["family", "unlimited"]),
    ("rolls-and-wraps", "Rolls & Wraps", "BTM Layout", ["Rolls", "Fast Food"], 3.9, 2870, 24, 220, False, ["budget", "late-night"]),
    ("sagar-cool-bar", "Sagar Cool Bar", "Malleshwaram", ["Beverages", "Juices", "Desserts"], 4.4, 3210, 16, 120, True, ["budget", "evening"]),
    ("cake-walk", "Cake Walk", "Whitefield", ["Desserts", "Bakery"], 4.5, 5100, 35, 350, True, ["celebration"]),
    ("annapurna-mess", "Annapurna Mess", "Rajajinagar", ["South Indian", "Meals", "Home Style"], 4.2, 6650, 27, 160, True, ["budget", "meals"]),
    ("coastal-curry-house", "Coastal Curry House", "Whitefield", ["Coastal", "Seafood", "South Indian"], 4.3, 2440, 38, 600, False, ["seafood", "family"]),
]

# restaurant_id -> list of (name, description, price, category, veg, spicy, tags)
MENUS: dict[str, list[tuple]] = {
    "dosa-corner": [
        ("Plain Dosa", "Crisp rice crepe with sambar and coconut chutney", 60, "Dosa", True, False, ["bestseller"]),
        ("Masala Dosa", "Crisp dosa with spiced potato filling", 80, "Dosa", True, False, ["bestseller"]),
        ("Butter Masala Dosa", "Masala dosa with extra butter", 95, "Dosa", True, False, []),
        ("Onion Dosa", "Dosa topped with onions and green chilli", 85, "Dosa", True, True, []),
        ("Rava Dosa", "Semolina dosa, extra crisp", 90, "Dosa", True, False, []),
        ("Idli Vada Combo", "Two idlis, one vada, sambar and chutney", 70, "Tiffin", True, False, ["budget", "combo"]),
        ("Filter Coffee", "Strong South Indian filter coffee", 30, "Beverages", True, False, []),
    ],
    "idli-express": [
        ("Idli (2 pcs)", "Steamed rice cakes with sambar and chutney", 45, "Idli", True, False, ["budget", "bestseller"]),
        ("Ghee Idli (2 pcs)", "Idlis drizzled with ghee and podi", 65, "Idli", True, False, []),
        ("Mini Idli Sambar", "Twelve mini idlis soaked in sambar", 75, "Idli", True, False, ["bestseller"]),
        ("Vada (2 pcs)", "Crisp medu vadas with chutney", 50, "Vada", True, False, []),
        ("Idli Vada Plate", "Two idlis and one vada", 65, "Combo", True, False, ["combo"]),
        ("Tomato Bath", "Spiced tomato semolina upma", 55, "Tiffin", True, True, []),
        ("Kesari Bath", "Sweet semolina halwa", 45, "Desserts", True, False, []),
        ("Buttermilk", "Salted spiced buttermilk", 25, "Beverages", True, False, []),
    ],
    "udupi-sagar": [
        ("Masala Dosa", "Udupi style masala dosa with coconut chutney", 90, "Dosa", True, False, ["bestseller"]),
        ("Set Dosa (3 pcs)", "Soft spongy dosas with saagu", 85, "Dosa", True, False, []),
        ("Neer Dosa (4 pcs)", "Delicate rice dosas with coconut chutney", 80, "Dosa", True, False, []),
        ("Idli Sambar (3 pcs)", "Soft idlis with Udupi sambar", 55, "Idli", True, False, []),
        ("Maddur Vada (2 pcs)", "Crisp semolina and onion vada", 60, "Snacks", True, False, ["bestseller"]),
        ("Ghee Pongal", "Rice and moong dal with pepper and ghee", 75, "Tiffin", True, False, []),
        ("South Indian Thali", "Rice, sambar, rasam, palya, curd and sweet", 180, "Meals", True, False, ["family", "combo"]),
        ("Filter Coffee", "Authentic Udupi filter coffee", 35, "Beverages", True, False, []),
    ],
    "namma-tiffin-room": [
        ("Idli (2 pcs)", "Home style idlis with chutney pudi", 40, "Idli", True, False, ["budget"]),
        ("Chow Chow Bath", "Kesari bath and khara bath combo", 70, "Tiffin", True, False, ["bestseller"]),
        ("Khara Bath", "Savoury semolina upma with vegetables", 50, "Tiffin", True, True, []),
        ("Ragi Dosa", "Finger millet dosa, high fibre", 65, "Dosa", True, False, ["healthy"]),
        ("Avalakki", "Flattened rice with coconut and jaggery", 45, "Snacks", True, False, []),
        ("Obbattu", "Sweet flatbread with jaggery and dal", 60, "Desserts", True, False, []),
        ("Majjige", "Fresh spiced buttermilk", 20, "Beverages", True, False, ["budget"]),
    ],
    "biryani-bhavan": [
        ("Hyderabadi Chicken Dum Biryani", "Long grain basmati with marinated chicken", 320, "Biryani", False, True, ["bestseller"]),
        ("Mutton Dum Biryani", "Slow cooked mutton biryani with saffron", 420, "Biryani", False, True, []),
        ("Veg Dum Biryani", "Basmati rice with vegetables and whole spices", 240, "Biryani", True, True, []),
        ("Egg Biryani", "Biryani with two boiled eggs", 260, "Biryani", False, True, []),
        ("Paneer Tikka Biryani", "Biryani with chargrilled paneer tikka", 290, "Biryani", True, True, []),
        ("Chicken 65", "Spicy fried chicken, Chennai style", 230, "Starters", False, True, ["spicy"]),
        ("Double Ka Meetha", "Hyderabadi bread pudding", 90, "Desserts", True, False, []),
        ("Sulaimani Chai", "Light spiced black tea", 40, "Beverages", True, False, []),
    ],
    "punjabi-tadka": [
        ("Paneer Butter Masala", "Paneer in creamy tomato gravy", 260, "Curries", True, False, ["bestseller"]),
        ("Dal Makhani", "Black dal slow cooked overnight", 220, "Curries", True, False, ["bestseller"]),
        ("Butter Chicken", "Tandoori chicken in tomato butter gravy", 320, "Curries", False, False, []),
        ("Chole Bhature", "Spicy chickpeas with two fluffy bhature", 180, "Combo", True, True, ["budget", "combo"]),
        ("Butter Naan (2 pcs)", "Soft tandoori naan brushed with butter", 80, "Breads", True, False, []),
        ("Tandoori Roti (2 pcs)", "Whole wheat roti from the tandoor", 50, "Breads", True, False, []),
        ("Jeera Rice", "Basmati rice tempered with cumin", 140, "Rice", True, False, []),
        ("Sweet Lassi", "Thick sweet yogurt drink", 70, "Beverages", True, False, []),
    ],
    "wok-and-roll": [
        ("Veg Hakka Noodles", "Stir fried noodles with vegetables", 190, "Noodles", True, True, ["bestseller"]),
        ("Chicken Hakka Noodles", "Noodles with shredded chicken", 230, "Noodles", False, True, []),
        ("Veg Fried Rice", "Wok tossed rice with vegetables", 180, "Rice", True, True, ["budget"]),
        ("Chilli Paneer", "Crisp paneer in spicy chilli sauce", 240, "Starters", True, True, ["spicy"]),
        ("Chicken Manchurian", "Fried chicken balls in Manchurian sauce", 250, "Starters", False, True, []),
        ("Veg Momos (6 pcs)", "Steamed dumplings with spicy chutney", 150, "Starters", True, True, ["budget"]),
        ("Chinese Bhel", "Crisp noodles tossed in tangy sauce", 130, "Snacks", True, True, []),
        ("Iced Lemon Tea", "Chilled lemon tea", 60, "Beverages", True, False, []),
    ],
    "pizza-piazza": [
        ("Margherita Pizza (8 inch)", "Classic tomato and mozzarella", 249, "Pizza", True, False, ["bestseller"]),
        ("Farmhouse Pizza (8 inch)", "Onion, capsicum, corn and mushroom", 329, "Pizza", True, False, []),
        ("Paneer Tikka Pizza (8 inch)", "Tandoori paneer with onion and capsicum", 359, "Pizza", True, True, []),
        ("Pepperoni Pizza (8 inch)", "Chicken pepperoni and mozzarella", 429, "Pizza", False, False, []),
        ("Garlic Breadsticks", "Baked breadsticks with garlic butter", 129, "Sides", True, False, ["budget"]),
        ("Cheesy Dip", "Creamy cheese dip", 49, "Sides", True, False, []),
        ("Choco Lava Cake", "Warm chocolate cake with molten centre", 99, "Desserts", True, False, ["bestseller"]),
        ("Cold Coffee", "Thick cold coffee with ice cream", 119, "Beverages", True, False, []),
    ],
    "chaat-gali": [
        ("Pani Puri (6 pcs)", "Crisp puris with spicy and sweet water", 50, "Chaat", True, True, ["bestseller", "budget"]),
        ("Bhel Puri", "Puffed rice with chutneys and sev", 50, "Chaat", True, True, ["budget"]),
        ("Sev Puri", "Puris topped with potato, chutney and sev", 60, "Chaat", True, True, []),
        ("Dahi Puri", "Puris with sweet yogurt and chutneys", 70, "Chaat", True, False, []),
        ("Masala Pav", "Pav with spicy masala and butter", 55, "Snacks", True, True, []),
        ("Aloo Tikki", "Fried potato patties with chutney", 60, "Snacks", True, True, []),
        ("Sugarcane Juice", "Fresh pressed sugarcane juice", 40, "Beverages", True, False, ["budget"]),
    ],
    "thali-house": [
        ("Unlimited Veg Thali", "Rotis, rice, dal, two sabzis, curd and sweet", 220, "Thali", True, False, ["bestseller", "unlimited"]),
        ("Mini Veg Thali", "Rotis, rice, dal and one sabzi", 150, "Thali", True, False, ["budget"]),
        ("Unlimited Chicken Thali", "Chicken curry, rotis, rice and salad", 320, "Thali", False, True, []),
        ("Paneer Thali", "Paneer curry, rotis, rice, dal and sweet", 260, "Thali", True, False, []),
        ("Rajasthani Thali", "Dal baati churma with gatte ki sabzi", 280, "Thali", True, False, ["family"]),
        ("Gujarati Thali", "Sweet and savoury Gujarati spread", 250, "Thali", True, False, []),
        ("Chaas", "Spiced buttermilk", 30, "Beverages", True, False, []),
    ],
    "rolls-and-wraps": [
        ("Veg Aloo Roll", "Paratha roll with spiced potato", 90, "Rolls", True, True, ["budget"]),
        ("Paneer Tikka Roll", "Roll with chargrilled paneer tikka", 140, "Rolls", True, True, ["bestseller"]),
        ("Chicken Seekh Roll", "Roll with minced chicken seekh kebab", 160, "Rolls", False, True, []),
        ("Egg Roll", "Roll with egg omelette and onion", 110, "Rolls", False, True, []),
        ("Double Egg Double Chicken Roll", "Loaded roll with egg and chicken", 210, "Rolls", False, True, []),
        ("Masala Fries", "Fries tossed in peri peri masala", 100, "Sides", True, True, []),
        ("Sweet Lime Soda", "Fresh lime soda, sweet", 60, "Beverages", True, False, []),
    ],
    "sagar-cool-bar": [
        ("Fresh Lime Soda", "Sweet and salted lime soda", 45, "Beverages", True, False, ["budget"]),
        ("Mango Milkshake", "Thick shake with fresh mango", 90, "Shakes", True, False, ["bestseller"]),
        ("Dry Fruit Milkshake", "Shake with almonds, cashew and pista", 120, "Shakes", True, False, []),
        ("Grape Juice", "Fresh grape juice", 70, "Juices", True, False, []),
        ("Watermelon Juice", "Chilled fresh watermelon juice", 60, "Juices", True, False, []),
        ("Fruit Salad", "Seasonal fruits with ice cream", 110, "Desserts", True, False, []),
        ("Gadbad Ice Cream", "Karnataka special layered ice cream", 120, "Desserts", True, False, ["bestseller"]),
    ],
    "cake-walk": [
        ("Chocolate Truffle Cake (500g)", "Rich chocolate truffle cake", 650, "Cakes", True, False, ["celebration"]),
        ("Black Forest Cake (500g)", "Chocolate sponge with cream and cherries", 600, "Cakes", True, False, ["bestseller"]),
        ("Red Velvet Pastry", "Single red velvet slice", 140, "Pastries", True, False, []),
        ("Choco Chip Cookies (6 pcs)", "Freshly baked chocolate chip cookies", 180, "Bakery", True, False, []),
        ("Veg Puff", "Crisp puff with spiced vegetables", 35, "Bakery", True, False, ["budget"]),
        ("Brownie", "Fudgy chocolate brownie", 90, "Desserts", True, False, []),
        ("Cold Coffee", "Chilled coffee with ice cream", 130, "Beverages", True, False, []),
    ],
    "annapurna-mess": [
        ("South Indian Meals", "Rice, sambar, rasam, palya and curd", 90, "Meals", True, False, ["budget", "bestseller"]),
        ("Full Meals with Payasam", "Meals with sweet payasam", 120, "Meals", True, False, ["combo"]),
        ("Idli (2 pcs)", "Soft idlis with sambar", 40, "Idli", True, False, ["budget"]),
        ("Masala Dosa", "Dosa with potato palya", 75, "Dosa", True, False, []),
        ("Bisi Bele Bath", "Rice, dal and vegetables with special masala", 80, "Rice", True, True, ["bestseller"]),
        ("Curd Rice", "Tempered curd rice with pomegranate", 60, "Rice", True, False, []),
        ("Filter Coffee", "Strong filter coffee", 25, "Beverages", True, False, ["budget"]),
    ],
    "coastal-curry-house": [
        ("Kori Gassi", "Mangalorean chicken curry with coconut", 380, "Curries", False, True, ["bestseller"]),
        ("Fish Curry Rice", "Coastal fish curry with steamed rice", 340, "Curries", False, True, []),
        ("Prawn Ghee Roast", "Prawns roasted in ghee and red chilli", 420, "Starters", False, True, ["spicy"]),
        ("Neer Dosa (4 pcs)", "Soft rice dosas", 90, "Dosa", True, False, []),
        ("Chicken Sukka", "Dry roasted chicken with coconut", 320, "Starters", False, True, []),
        ("Veg Gassi", "Coconut vegetable curry", 260, "Curries", True, True, []),
        ("Sol Kadhi", "Pink kokum and coconut drink", 70, "Beverages", True, False, []),
        ("Elaneer Payasam", "Tender coconut kheer", 130, "Desserts", True, False, []),
    ],
}

USERS = [
    {
        "id": "user-demo-1",
        "name": "Divya",
        "phone": "+919876543210",
        "preferred_language": "kn",
        "addresses": [
            {
                "id": "addr-home",
                "label": "Home",
                "line1": "Flat 302, Sri Krishna Residency",
                "line2": "12th Main, Indiranagar",
                "area": "Indiranagar",
                "city": "Bengaluru",
                "pincode": "560038",
                "is_default": True,
            },
            {
                "id": "addr-college",
                "label": "College",
                "line1": "Block C, RV College of Engineering",
                "line2": "Mysore Road",
                "area": "Rajarajeshwari Nagar",
                "city": "Bengaluru",
                "pincode": "560059",
                "is_default": False,
            },
        ],
    }
]


def slug(text: str) -> str:
    return "".join(ch if ch.isalnum() else "-" for ch in text.lower()).strip("-").replace("--", "-")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    restaurants = []
    for (rid, name, area, cuisines, rating, ratings, mins, cost, veg_only, tags) in RESTAURANTS:
        restaurants.append(
            {
                "id": rid,
                "name": name,
                "area": area,
                "city": "Bengaluru",
                "cuisines": cuisines,
                "rating": rating,
                "rating_count": ratings,
                "delivery_time_min": mins,
                "cost_for_two": cost,
                "veg_only": veg_only,
                "tags": tags,
                "image": rid,
            }
        )

    items = []
    for restaurants_id, rows in MENUS.items():
        for index, (name, desc, price, category, veg, spicy, tags) in enumerate(rows, start=1):
            items.append(
                {
                    "id": f"{restaurants_id}-{index:02d}",
                    "restaurant_id": restaurants_id,
                    "name": name,
                    "description": desc,
                    "price": price,
                    "category": category,
                    "veg": veg,
                    "spicy": spicy,
                    "tags": tags,
                    "in_stock": True,
                }
            )

    (OUT / "restaurants.json").write_text(json.dumps(restaurants, indent=2, ensure_ascii=False) + "\n")
    (OUT / "menus.json").write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n")
    (OUT / "users.json").write_text(json.dumps(USERS, indent=2, ensure_ascii=False) + "\n")
    (OUT / "fees.json").write_text(json.dumps(FEE_CONFIG, indent=2) + "\n")

    print(f"restaurants: {len(restaurants)}")
    print(f"menu items:  {len(items)}")
    print(f"users:       {len(USERS)}")


if __name__ == "__main__":
    main()
