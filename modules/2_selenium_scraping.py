"""
Scrapes product data via Selenium.
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchElementException

from pprint import pprint
from time import sleep
import json
import re

from load_django import *
from parser_app.models import Products

url = "https://brain.com.ua/"
query = "Apple iPhone 15 128GB Black"

product_model = Products()

def clean_text(text):
    # Normalize text by collapsing whitespace and removing non-breaking spaces
    if not text:
        return None
    return re.sub(r'\s+', ' ', text.replace('\xa0', ' ')).strip()

def quit_driver(driver):
    # Close browser instance
    driver.quit()

def get_url(driver, url):
    # Open product website
    driver.get(url)
    sleep(2)

def search_product(driver):
    # Search for product using query
    try:
        search_input = driver.find_element(By.XPATH, "//input[@class='search-button-first-form']/preceding-sibling::input[@class='quick-search-input']")
        search_input.clear()
        search_input.send_keys(query)
        search_input.send_keys(Keys.ENTER)
        sleep(3)
    except NoSuchElementException:
        print("Error: search input element not found")

def go_to_page_product(driver):
    # Navigate to first product from results
    try:
        first_element = driver.find_element(By.XPATH, "//div[contains(@class, 'product-wrapper')]")
        a_element = first_element.find_element(By.TAG_NAME, "a")
        a_element.click()
        sleep(3)
    except NoSuchElementException:
        print("Error: product link element not found")

def get_data(driver):
    # Extract all product fields from product page
    product_data = {}

    def get_text(xpath):
        # Get cleaned textContent from XPath
        try:
            element = driver.find_element(By.XPATH, xpath)
            element_text = element.get_attribute("textContent")
            return clean_text(element_text) if element_text else None
        except NoSuchElementException:
            return None

    def get_int(xpath):
        # Convert extracted text into integer
        text = get_text(xpath)
        if text:
            return int(text.replace(" ", "").replace("\u00A0", ""))
        return None

    # Full name
    product_data['full_name'] = get_text("//h1[contains(@class,'desktop-only-title')]")

    # Color
    color_xpath = "//span[text()='Колір']/following-sibling::span//a | //span[text()='Колір']/following-sibling::span"
    product_data['color'] = get_text(color_xpath)

    # Storage capacity
    storage_xpath = "//span[text()=\"Вбудована пам'ять\"]/following-sibling::span//a | //span[text()=\"Вбудована пам'ять\"]/following-sibling::span"
    product_data['storage_capacity'] = get_text(storage_xpath)

    # Seller
    seller_xpath = "//span[text()='Виробник']/following-sibling::span//a | //span[text()='Виробник']/following-sibling::span"
    product_data['seller'] = get_text(seller_xpath)

    # Product code
    product_data['product_code'] = get_text("//span[contains(@class,'br-pr-code-val')]")

    # Prices
    product_data['price_regular'] = get_int("//div[contains(@class,'br-pr-np')]//span")
    product_data['price_discount'] = get_int("//div[contains(@class,'br-pr-op')]//span")

    # Photos list
    try:
        imgs = driver.find_elements(By.XPATH, "//div[contains(@class,'br-pr-slider')]//img")
        img_list = []
        for img in imgs:
            src = img.get_attribute("src")
            if src and src != "https://brain.com.ua/static/images/no-photo.png" and src not in img_list:
                img_list.append(src)
        product_data['photos'] = img_list if img_list else None
    except NoSuchElementException:
        print("Error: photo slider elements not found")
        product_data['photos'] = None

    # Series (article)
    series_xpath = "//span[text()='Артикул']/following-sibling::span//a | //span[text()='Артикул']/following-sibling::span"
    product_data['series'] = get_text(series_xpath)

    # Display diagonal
    display_xpath = "//span[text()='Діагональ екрану']/following-sibling::span//a | //span[text()='Діагональ екрану']/following-sibling::span"
    product_data['display_diagonal'] = get_text(display_xpath)

    # Review count
    review_count = get_int("//a[contains(@class,'reviews-count')]//span")
    product_data['review_count'] = review_count if review_count is not None else None

    # Display resolution
    display_res_xpath = "//span[text()='Роздільна здатність екрану']/following-sibling::span//a | //span[text()='Роздільна здатність екрану']/following-sibling::span"
    product_data['display_resolution'] = get_text(display_res_xpath)

    # Specifications table
    try:
        spec_obj = {}
        blocks = driver.find_elements(By.XPATH, "//div[contains(@class,'br-pr-chr')]/div[contains(@class,'br-pr-chr-item')]")
        for block in blocks:
            block_name = clean_text(block.find_element(By.XPATH, ".//h3").get_attribute("textContent"))
            specs_dict = {}
            items = block.find_elements(By.XPATH, ".//h3/following-sibling::div/div")
            for item in items:
                spans = item.find_elements(By.XPATH, ".//span")
                if len(spans) >= 2:
                    key = clean_text(spans[0].get_attribute("textContent"))
                    value = clean_text(spans[1].get_attribute("textContent"))
                    specs_dict[key] = value
            spec_obj[block_name] = specs_dict
        product_data['specifications'] = json.dumps(spec_obj, ensure_ascii=False, indent=4)
    except NoSuchElementException:
        print("Error: specifications block not found")
        product_data['specifications'] = None

    # Link
    product_data['link'] = driver.current_url

    pprint(product_data)

    # Save to database
    for key, value in product_data.items():
        setattr(product_model, key, value)
    product_model.save()


if __name__ == "__main__":
    try:
        chrome_options = webdriver.ChromeOptions()
        chrome_options.add_argument("--start-maximized")
        driver = webdriver.Chrome(options=chrome_options)
        get_url(driver, url)
        search_product(driver)
        go_to_page_product(driver)
        get_data(driver)
        sleep(5)
        quit_driver(driver)
    except KeyboardInterrupt:
        print("Error: script interrupted by user")
        quit_driver(driver)
