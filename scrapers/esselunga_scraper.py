"""
Esselunga supermarket scraper

Note: This scraper is based on common e-commerce patterns.
The actual selectors and URLs may need to be updated based on Esselunga's current website structure.
Always check robots.txt and terms of service before scraping.
"""
import logging
import re
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class EsselungaScraper(BaseScraper):
    """Scraper for Esselunga online store"""

    def __init__(self, config=None):
        super().__init__(config)
        self.base_url = "https://www.esselunga.it"
        self.supermarket_name = "esselunga"

        # URL patterns (may need updating based on actual site)
        self.search_url = f"{self.base_url}/commerce/ricerca"
        self.login_url = f"{self.base_url}/commerce/login"
        self.cart_url = f"{self.base_url}/commerce/carrello"

    def search_product(self, product_name):
        """
        Search for products on Esselunga

        Args:
            product_name: Name of product to search

        Returns:
            List of product dictionaries
        """
        logger.info(f"Searching Esselunga for: {product_name}")

        try:
            # Use Selenium for dynamic content
            driver = self.get_driver()
            driver.get(self.search_url)

            self.rate_limit()

            # Find search box and enter product name
            search_box = self.wait_for_element(
                driver,
                By.CSS_SELECTOR,
                'input[type="search"], input[name="q"], input[placeholder*="Cerca"]'
            )

            if not search_box:
                logger.error("Search box not found")
                return []

            search_box.clear()
            search_box.send_keys(product_name)
            search_box.send_keys(Keys.RETURN)

            # Wait for results to load
            self.rate_limit(2, 4)

            # Parse results
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            products = self._parse_search_results(soup)

            logger.info(f"Found {len(products)} products for '{product_name}'")
            return products

        except Exception as e:
            logger.error(f"Error searching Esselunga: {e}")
            return []

    def _parse_search_results(self, soup):
        """
        Parse product search results from HTML

        Args:
            soup: BeautifulSoup object

        Returns:
            List of product dictionaries
        """
        products = []

        # Common selectors for product cards (update based on actual site)
        product_cards = soup.find_all(['div', 'article'], class_=re.compile(
            r'product|item|card', re.IGNORECASE
        ))

        if not product_cards:
            # Try alternative selectors
            product_cards = soup.find_all('li', class_=re.compile(r'product', re.IGNORECASE))

        for card in product_cards[:10]:  # Limit to first 10 results
            try:
                product_data = self._extract_product_info(card)
                if product_data:
                    products.append(product_data)
            except Exception as e:
                logger.warning(f"Error parsing product card: {e}")
                continue

        return products

    def _extract_product_info(self, card_element):
        """
        Extract product information from HTML element

        Args:
            card_element: BeautifulSoup element

        Returns:
            Dictionary with product info or None
        """
        # Extract name
        name_elem = card_element.find(['h2', 'h3', 'h4'], class_=re.compile(r'name|title', re.IGNORECASE))
        if not name_elem:
            name_elem = card_element.find('a', class_=re.compile(r'name|title', re.IGNORECASE))

        if not name_elem:
            return None

        name = name_elem.get_text(strip=True)

        # Extract brand (optional)
        brand_elem = card_element.find(class_=re.compile(r'brand|marca', re.IGNORECASE))
        brand = brand_elem.get_text(strip=True) if brand_elem else None

        # Extract price
        price_elem = card_element.find(class_=re.compile(r'price(?!.*unit)', re.IGNORECASE))
        if not price_elem:
            price_elem = card_element.find('span', string=re.compile(r'€|EUR'))

        price = self.extract_price(price_elem.get_text(strip=True)) if price_elem else None

        # Extract unit price (e.g., €/kg)
        unit_price_elem = card_element.find(class_=re.compile(r'unit.*price|price.*unit', re.IGNORECASE))
        unit_price = self.extract_price(unit_price_elem.get_text(strip=True)) if unit_price_elem else None

        # Extract URL
        link_elem = card_element.find('a', href=True)
        url = link_elem['href'] if link_elem else None
        if url and not url.startswith('http'):
            url = self.base_url + url

        # Check if in stock
        stock_elem = card_element.find(string=re.compile(r'disponibile|in stock|disponibilità', re.IGNORECASE))
        out_of_stock = card_element.find(string=re.compile(r'non disponibile|out of stock|esaurito', re.IGNORECASE))
        in_stock = bool(stock_elem) or not bool(out_of_stock)

        # Check if on sale
        sale_elem = card_element.find(class_=re.compile(r'sale|promo|offerta|sconto', re.IGNORECASE))
        on_sale = bool(sale_elem)

        # Extract sale price if on sale
        sale_price = None
        if on_sale:
            sale_price_elem = card_element.find(class_=re.compile(r'sale.*price|promo.*price', re.IGNORECASE))
            if sale_price_elem:
                sale_price = self.extract_price(sale_price_elem.get_text(strip=True))

        # Extract image
        img_elem = card_element.find('img')
        image_url = img_elem.get('src') or img_elem.get('data-src') if img_elem else None

        # Extract unit (kg, l, pz)
        unit = self._extract_unit(name, card_element)

        return {
            'name': name,
            'brand': brand,
            'price': sale_price if sale_price else price,
            'unit_price': unit_price,
            'unit': unit,
            'in_stock': in_stock,
            'on_sale': on_sale,
            'sale_price': sale_price,
            'url': url,
            'image_url': image_url
        }

    def _extract_unit(self, name, element):
        """
        Extract product unit (kg, l, pz, etc.)

        Args:
            name: Product name
            element: HTML element

        Returns:
            str: Unit or None
        """
        # Common unit patterns
        unit_patterns = {
            r'\b(\d+(?:[.,]\d+)?)\s*kg\b': 'kg',
            r'\b(\d+(?:[.,]\d+)?)\s*l(?:t|itri?)?\b': 'l',
            r'\b(\d+)\s*pz\b': 'pz',
            r'\b(\d+)\s*pezzi\b': 'pz',
            r'\b(\d+(?:[.,]\d+)?)\s*g\b': 'g',
            r'\b(\d+(?:[.,]\d+)?)\s*ml\b': 'ml',
        }

        text = name + ' ' + element.get_text()

        for pattern, unit in unit_patterns.items():
            if re.search(pattern, text, re.IGNORECASE):
                return unit

        return 'pz'  # Default to pieces

    def login(self, username, password):
        """
        Login to Esselunga account

        Args:
            username: Email or username
            password: Password

        Returns:
            bool: True if login successful
        """
        logger.info("Attempting to login to Esselunga")

        try:
            driver = self.get_driver()
            driver.get(self.login_url)

            self.rate_limit()

            # Find username field
            username_field = self.wait_for_element(
                driver,
                By.CSS_SELECTOR,
                'input[type="email"], input[name="username"], input[name="email"]'
            )

            if not username_field:
                logger.error("Username field not found")
                return False

            username_field.clear()
            username_field.send_keys(username)

            # Find password field
            password_field = driver.find_element(
                By.CSS_SELECTOR,
                'input[type="password"]'
            )

            password_field.clear()
            password_field.send_keys(password)

            # Find and click login button
            login_button = driver.find_element(
                By.CSS_SELECTOR,
                'button[type="submit"], input[type="submit"], button[class*="login"]'
            )

            self.safe_click(driver, login_button)

            # Wait for redirect/login confirmation
            self.rate_limit(3, 5)

            # Check if login was successful
            # Look for user account indicator or error messages
            error_elem = driver.find_elements(
                By.CSS_SELECTOR,
                '[class*="error"], [class*="alert"]'
            )

            if error_elem and any('password' in e.text.lower() or 'credenziali' in e.text.lower() for e in error_elem):
                logger.error("Login failed: Invalid credentials")
                return False

            self.logged_in = True
            logger.info("Login successful")
            return True

        except Exception as e:
            logger.error(f"Login error: {e}")
            return False

    def add_to_cart(self, product_url, quantity):
        """
        Add product to cart

        Args:
            product_url: URL of product page
            quantity: Quantity to add

        Returns:
            bool: True if successful
        """
        logger.info(f"Adding product to cart: {product_url} (qty: {quantity})")

        if not self.logged_in:
            logger.error("Not logged in. Please login first.")
            return False

        try:
            driver = self.get_driver()
            driver.get(product_url)

            self.rate_limit()

            # Find quantity input
            qty_input = self.wait_for_element(
                driver,
                By.CSS_SELECTOR,
                'input[type="number"], input[name*="quantity"], input[name*="qty"]'
            )

            if qty_input:
                qty_input.clear()
                qty_input.send_keys(str(int(quantity)))

            # Find add to cart button
            add_button = self.wait_for_element(
                driver,
                By.CSS_SELECTOR,
                'button[class*="add-to-cart"], button[class*="aggiungi"], input[value*="Aggiungi"]'
            )

            if not add_button:
                logger.error("Add to cart button not found")
                return False

            self.safe_click(driver, add_button)

            # Wait for confirmation
            self.rate_limit(2, 3)

            # Check for success message or cart update
            success = self.wait_for_element(
                driver,
                By.CSS_SELECTOR,
                '[class*="success"], [class*="added"], [class*="cart-updated"]',
                timeout=5
            )

            if success:
                logger.info("Product added to cart successfully")
                return True
            else:
                logger.warning("Could not confirm product was added to cart")
                return True  # Assume success if no error

        except Exception as e:
            logger.error(f"Error adding to cart: {e}")
            return False

    def checkout(self):
        """
        Complete checkout process

        Returns:
            dict: Order result
        """
        logger.info("Starting checkout process")

        if not self.logged_in:
            return {
                'success': False,
                'error': 'Not logged in'
            }

        try:
            driver = self.get_driver()
            driver.get(self.cart_url)

            self.rate_limit()

            # Find checkout button
            checkout_button = self.wait_for_element(
                driver,
                By.CSS_SELECTOR,
                'button[class*="checkout"], a[href*="checkout"], button[class*="procedi"]'
            )

            if not checkout_button:
                return {
                    'success': False,
                    'error': 'Checkout button not found'
                }

            self.safe_click(driver, checkout_button)
            self.rate_limit(3, 5)

            # Note: Full checkout automation is complex and may violate ToS
            # This is a simplified version that stops at checkout page
            # In production, consider manual confirmation or API integration

            # Check if we reached checkout page
            if 'checkout' in driver.current_url.lower() or 'conferma' in driver.current_url.lower():
                logger.info("Reached checkout page - manual confirmation required")
                return {
                    'success': True,
                    'order_reference': None,
                    'message': 'Checkout page reached - manual confirmation required',
                    'checkout_url': driver.current_url
                }
            else:
                return {
                    'success': False,
                    'error': 'Could not reach checkout page'
                }

        except Exception as e:
            logger.error(f"Checkout error: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def get_cart_contents(self):
        """
        Get current cart contents

        Returns:
            List of cart items
        """
        if not self.logged_in:
            logger.error("Not logged in")
            return []

        try:
            driver = self.get_driver()
            driver.get(self.cart_url)
            self.rate_limit()

            soup = BeautifulSoup(driver.page_source, 'html.parser')

            cart_items = []
            item_elements = soup.find_all(class_=re.compile(r'cart.*item|item.*cart', re.IGNORECASE))

            for item in item_elements:
                name_elem = item.find(class_=re.compile(r'name|title', re.IGNORECASE))
                price_elem = item.find(class_=re.compile(r'price', re.IGNORECASE))
                qty_elem = item.find(['input', 'span'], attrs={'name': re.compile(r'qty|quantity', re.IGNORECASE)})

                if name_elem and price_elem:
                    cart_items.append({
                        'name': name_elem.get_text(strip=True),
                        'price': self.extract_price(price_elem.get_text(strip=True)),
                        'quantity': qty_elem.get('value') if qty_elem else 1
                    })

            return cart_items

        except Exception as e:
            logger.error(f"Error getting cart contents: {e}")
            return []
