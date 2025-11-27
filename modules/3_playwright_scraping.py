"""
Scrapes product data via Playwright.
"""

from playwright.async_api import async_playwright, Error
from asgiref.sync import sync_to_async
import asyncio

from pprint import pprint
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

async def get_text(page, xpath):
    # Get cleaned textContent from XPath
    try:
        element = page.locator(f"xpath={xpath}").first
        text = await element.evaluate("el => el.textContent")
        return clean_text(text)
    except:
        return None

async def get_int(page, xpath):
    # Convert extracted text into integer
    text = await get_text(page, xpath)
    if text:
        return int(text.replace(" ", "").replace("\u00A0", ""))
    return None

@sync_to_async
def save_data(product_data):
    # Save to database
    for key, value in product_data.items():
        setattr(product_model, key, value)
    product_model.save()

async def search_product(page, query, browser):
    # Search for product using query
    try:
        locator = "//input[@class='search-button-first-form']/preceding-sibling::input[@class='quick-search-input']"
        search_input = page.locator(locator)

        await search_input.fill("")
        await search_input.type(query)
        await search_input.press("Enter")
        await page.wait_for_timeout(300)

    except Error as nameError:
        print(f"Error: search input element not found: {nameError}")
        await browser.close()
        return False

    return True

async def go_to_page_product(page, browser):
    # Navigate to first product from results
    try:
        first_element = page.locator("//div[contains(@class, 'product-wrapper')]").first
        link = first_element.locator("a").first
        await link.click()
        await page.wait_for_timeout(300)

    except TimeoutError:
        print("Error: product link not found")
        await browser.close()
        return False

    return True

async def get_data(page):
    # Extract all product fields from product page
    product_data = {}

    # Full name
    product_data['full_name'] = await get_text(page, "//h1[contains(@class,'desktop-only-title')]")

    # Color
    color_xpath = "//span[text()='Колір']/following-sibling::span//a | //span[text()='Колір']/following-sibling::span"
    product_data['color'] = await get_text(page, color_xpath)

    # Storage capacity
    storage_xpath = "//span[text()=\"Вбудована пам'ять\"]/following-sibling::span//a | //span[text()=\"Вбудована пам'ять\"]/following-sibling::span"
    product_data['storage_capacity'] = await get_text(page, storage_xpath)

    # Seller
    seller_xpath = "//span[text()='Виробник']/following-sibling::span//a | //span[text()='Виробник']/following-sibling::span"
    product_data['seller'] = await get_text(page, seller_xpath)

    # Product code
    product_data['product_code'] = await get_text(page, "//span[contains(@class,'br-pr-code-val')]")

    # Prices
    product_data['price_regular'] = await get_int(page, "//div[contains(@class,'br-pr-np')]//span")
    product_data['price_discount'] = await get_int(page, "//div[contains(@class,'br-pr-op')]//span")

    # Photos list
    img_elements = page.locator("xpath=//div[contains(@class,'br-pr-slider')]//img")
    img_list = []
    count = await img_elements.count()
    for i in range(count):
        src = await img_elements.nth(i).get_attribute("src")
        if src and src != "https://brain.com.ua/static/images/no-photo.png" and src not in img_list:
            img_list.append(src)
    product_data['photos'] = img_list or None

    # Series (article)
    series_xpath = "//span[text()='Артикул']/following-sibling::span//a | //span[text()='Артикул']/following-sibling::span"
    product_data['series'] = await get_text(page, series_xpath)

    # Display diagonal
    display_xpath = "//span[text()='Діагональ екрану']/following-sibling::span//a | //span[text()='Діагональ екрану']/following-sibling::span"
    product_data['display_diagonal'] = await get_text(page, display_xpath)

    # Review count
    review_count = await get_int(page, "//a[contains(@class,'reviews-count')]//span")
    product_data['review_count'] = review_count if review_count is not None else None

    # Display resolution
    display_res_xpath = "//span[text()='Роздільна здатність екрану']/following-sibling::span//a | //span[text()='Роздільна здатність екрану']/following-sibling::span"
    product_data['display_resolution'] = await get_text(page, display_res_xpath)

    # Specifications table
    try:
        spec_obj = {}
        blocks = page.locator("xpath=//div[contains(@class,'br-pr-chr')]/div[contains(@class,'br-pr-chr-item')]")
        blocks_count = await blocks.count()

        for i in range(blocks_count):
            block = blocks.nth(i)
            block_name = clean_text(await block.locator("xpath=.//h3").evaluate("el => el.textContent"))

            specs_dict = {}
            items = block.locator("xpath=.//h3/following-sibling::div/div")
            items_count = await items.count()

            for j in range(items_count):
                spans_locator = items.nth(j).locator("xpath=.//span")
                if await spans_locator.count() >= 2:
                    key = clean_text(await spans_locator.nth(0).evaluate("el => el.textContent"))
                    value = clean_text(await spans_locator.nth(1).evaluate("el => el.textContent"))
                    specs_dict[key] = value

            spec_obj[block_name] = specs_dict

        product_data['specifications'] = json.dumps(spec_obj, ensure_ascii=False, indent=4)

    except:
        print("Error: specifications block not found")
        product_data['specifications'] = None

    # Link
    product_data['link'] = page.url

    pprint(product_data)

    return product_data

async def main():
    try:
        async with async_playwright() as p:
            try:
                # Launch browser
                browser = await p.chromium.launch(headless=False)
            except Error as nameError:
                print(f"Error: unable to launch browser: {nameError}")
                return

            page = await browser.new_page()

            await page.goto(url)
            await page.wait_for_timeout(2000)

            if not await search_product(page, query, browser):
                return

            if not await go_to_page_product(page, browser):
                return

            product_data = await get_data(page)

            await save_data(product_data)

            await browser.close()

    except KeyboardInterrupt:
        print("Error: script interrupted by user")
        await browser.close()
    except Exception as nameError:
        print(f"Error: unhandled exception: {nameError}")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
