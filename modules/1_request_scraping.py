"""
Scrapes product data via Requests.
"""

import requests
from bs4 import BeautifulSoup
from pprint import pprint
import json
import re

from load_django import *
from parser_app.models import Products

product_model = Products()

url = 'https://brain.com.ua/ukr/Mobilniy_telefon_Apple_iPhone_16_Pro_Max_256GB_Black_Titanium-p1145443.html'

headers = {}
cookies = {}

# Send HTTP GET request to the product page
response = requests.get(url, headers=headers, cookies=cookies)

def clean_text(text):
    # Normalize text by collapsing whitespace and removing non-breaking spaces
    if not text:
        return None
    return re.sub(r'\s+', ' ', text.replace('\xa0', ' ')).strip()

if response.status_code == 200:
    # Parse HTML content with BeautifulSoup
    soup = BeautifulSoup(response.text, 'html.parser')
    product_data = {}

    try:
        # Full name
        product_data['full_name'] = soup.find("h1", class_="desktop-only-title").get_text(strip=True)
    except AttributeError:
        product_data['full_name'] = None

    try:
        # Color
        product_data['color'] = None
        color_block = soup.find("span", string="Колір").find_next("span")
        if color_block.find("a"):
            product_data['color'] = color_block.find("a").get_text(strip=True)
        elif color_block.get_text():
            product_data['color'] = color_block.get_text(strip=True)
    except AttributeError:
        product_data['color'] = None

    try:
        # Storage capacity
        product_data['storage_capacity'] = None
        storage_capacity_block = soup.find("span", string="Вбудована пам'ять").find_next("span")
        if storage_capacity_block.find("a"):
            product_data['storage_capacity'] = storage_capacity_block.find("a").get_text(strip=True)
        elif storage_capacity_block.get_text():
            product_data['storage_capacity'] = storage_capacity_block.get_text(strip=True)
    except AttributeError:
        product_data['storage_capacity'] = None

    try:
        # Seller
        product_data['seller'] = None
        seller_block = soup.find("span", string="Виробник").find_next("span")
        if seller_block.find("a"):
            product_data['seller'] = seller_block.find("a").get_text(strip=True)
        elif seller_block.get_text():
            product_data['seller'] = seller_block.get_text(strip=True)
    except AttributeError:
        product_data['seller'] = None

    try:
        # Product code
        product_data['product_code'] = soup.find("span", class_="br-pr-code-val").get_text(strip=True)
    except AttributeError:
        product_data['product_code'] = None
    
    # Prices
    try:
        price_regular = soup.find("div", class_="br-pr-np").find("span").get_text(strip=True)
        product_data['price_regular'] = int(price_regular.replace(" ", "").replace("\u00A0", ""))
    except AttributeError:
        product_data['price_regular'] = None

    try:
        price_discount = soup.find("div", class_="br-pr-op").find("span").get_text(strip=True)
        product_data['price_discount'] = int(price_discount.replace(" ", "").replace("\u00A0", ""))
    except AttributeError:
        product_data['price_discount'] = None
    
    try:
        # Photos list
        img_list = []
        img_items = soup.find("div", class_="br-pr-slider").find_all("img")

        for img in img_items:
            if img["src"] == "https://brain.com.ua/static/images/no-photo.png" or img["src"] in img_list:
                continue
            img_list.append(img["src"])

        product_data['photos'] = img_list
    except AttributeError:
        product_data['photos'] = None

    try:
        # Series (article)
        product_data['series'] = None
        series_block = soup.find("span", string="Артикул").find_next("span")
        if series_block.find("a"):
            product_data['series'] = series_block.find("a").get_text(strip=True)
        elif series_block.get_text():
            product_data['series'] = series_block.get_text(strip=True)
    except AttributeError:
        product_data['series'] = None
    
    try:
        # Display diagonal
        product_data['display_diagonal'] = None
        display_diagonal_block = soup.find("span", string="Діагональ екрану").find_next("span")
        if display_diagonal_block.find("a"):
            product_data['display_diagonal'] = display_diagonal_block.find("a").get_text(strip=True)
        elif display_diagonal_block.get_text():
            product_data['display_diagonal'] = display_diagonal_block.get_text(strip=True)
    except AttributeError:
        product_data['display_diagonal'] = None

    try:
        # Review count
        review_count_str = soup.find("a", class_="reviews-count").find("span").get_text(strip=True)
        product_data['review_count'] = int(review_count_str)
    except AttributeError:
        product_data['review_count'] = None

    try:
        # Display resolution
        product_data['display_resolution'] = None
        display_resolution_block = soup.find("span", string="Роздільна здатність екрану").find_next("span")
        if display_resolution_block.find("a"):
            product_data['display_resolution'] = display_resolution_block.find("a").get_text(strip=True)
        elif display_resolution_block.get_text():
            product_data['display_resolution'] = display_resolution_block.get_text(strip=True)
    except AttributeError:
        product_data['display_resolution'] = None

    try:
        # Specifications table
        spec_obj = {}
        spec_elements = soup.find("div", class_="br-pr-chr").find_all("div", class_="br-pr-chr-item")

        for block in spec_elements:
            block_name = clean_text(block.find("h3").get_text())
            specs_dict = {}
            
            for item in block.find("h3").find_next_sibling("div").find_all("div", recursive=False):
                spans = item.find_all("span")
                if len(spans) >= 2:
                    key = clean_text(spans[0].get_text())
                    value = clean_text(spans[1].get_text(" "))
                    specs_dict[key] = value

            spec_obj[block_name] = specs_dict

        product_data['specifications'] = json.dumps(spec_obj, ensure_ascii=False, indent=4)
    except AttributeError:
        product_data['specifications'] = None

    # Link
    product_data['link'] = url

    pprint(product_data)

    # Save to database
    for key, value in product_data.items():
        setattr(product_model, key, value)
    product_model.save()
else:
    print(f"Error: {response.status_code}")
