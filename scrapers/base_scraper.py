"""
Base scraper class with common functionality
"""
import time
import random
import logging
import requests
from abc import ABC, abstractmethod
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Abstract base class for supermarket scrapers"""

    def __init__(self, config=None):
        """
        Initialize base scraper

        Args:
            config: Configuration object with scraping settings
        """
        self.config = config
        self.base_url = ""
        self.supermarket_name = ""

        # HTTP headers for requests
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                         '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }

        # Session for maintaining cookies
        self.session = requests.Session()
        self.session.headers.update(self.headers)

        # Selenium driver (lazy initialization)
        self._driver = None
        self.logged_in = False

    @abstractmethod
    def search_product(self, product_name):
        """
        Search for a product

        Args:
            product_name: Name of product to search

        Returns:
            List of dictionaries with product information:
            [
                {
                    'name': str,
                    'brand': str,
                    'price': float,
                    'unit_price': float,
                    'unit': str,
                    'in_stock': bool,
                    'on_sale': bool,
                    'sale_price': float,
                    'url': str,
                    'image_url': str
                }
            ]
        """
        pass

    @abstractmethod
    def login(self, username, password):
        """
        Login to supermarket website

        Args:
            username: User's username/email
            password: User's password

        Returns:
            bool: True if login successful, False otherwise
        """
        pass

    @abstractmethod
    def add_to_cart(self, product_url, quantity):
        """
        Add product to cart

        Args:
            product_url: URL of product page
            quantity: Quantity to add

        Returns:
            bool: True if successful, False otherwise
        """
        pass

    @abstractmethod
    def checkout(self):
        """
        Complete checkout process

        Returns:
            dict: Order information or error details
            {
                'success': bool,
                'order_reference': str,
                'error': str
            }
        """
        pass

    def get_driver(self):
        """
        Get or create Selenium WebDriver

        Returns:
            WebDriver instance
        """
        if self._driver is None:
            chrome_options = Options()
            chrome_options.add_argument('--headless')  # Run in background
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument(f'user-agent={self.headers["User-Agent"]}')
            chrome_options.add_argument('--window-size=1920,1080')

            # Disable images for faster loading
            prefs = {
                'profile.managed_default_content_settings.images': 2
            }
            chrome_options.add_experimental_option('prefs', prefs)

            try:
                service = Service(ChromeDriverManager().install())
                self._driver = webdriver.Chrome(service=service, options=chrome_options)
                self._driver.set_page_load_timeout(
                    self.config.SCRAPING_TIMEOUT if self.config else 30
                )
            except Exception as e:
                logger.error(f"Failed to initialize Chrome driver: {e}")
                raise

        return self._driver

    def close_driver(self):
        """Close Selenium WebDriver if open"""
        if self._driver:
            try:
                self._driver.quit()
            except Exception as e:
                logger.error(f"Error closing driver: {e}")
            finally:
                self._driver = None
                self.logged_in = False

    def rate_limit(self, min_delay=1, max_delay=3):
        """
        Add random delay to avoid rate limiting

        Args:
            min_delay: Minimum delay in seconds
            max_delay: Maximum delay in seconds
        """
        if self.config:
            delay = self.config.RATE_LIMIT_DELAY
            time.sleep(delay + random.uniform(0, 1))
        else:
            time.sleep(random.uniform(min_delay, max_delay))

    def retry_on_failure(self, func, max_retries=3, *args, **kwargs):
        """
        Retry a function on failure

        Args:
            func: Function to retry
            max_retries: Maximum number of retries
            *args, **kwargs: Arguments to pass to function

        Returns:
            Function result or None if all retries failed
        """
        retries = max_retries if not self.config else self.config.SCRAPING_RETRY

        for attempt in range(retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.warning(f"Attempt {attempt + 1}/{retries} failed: {e}")
                if attempt < retries - 1:
                    self.rate_limit()
                else:
                    logger.error(f"All {retries} attempts failed")
                    return None

    def extract_price(self, price_string):
        """
        Extract numeric price from string

        Args:
            price_string: Price string (e.g., "€ 2,50", "2.50 EUR")

        Returns:
            float: Numeric price or None if parsing fails
        """
        if not price_string:
            return None

        try:
            # Remove currency symbols and spaces
            price_clean = price_string.replace('€', '').replace('EUR', '').strip()

            # Handle comma as decimal separator (Italian format)
            price_clean = price_clean.replace(',', '.')

            # Remove any remaining non-numeric characters except decimal point
            price_clean = ''.join(c for c in price_clean if c.isdigit() or c == '.')

            return float(price_clean)
        except (ValueError, AttributeError) as e:
            logger.warning(f"Failed to parse price '{price_string}': {e}")
            return None

    def wait_for_element(self, driver, by, value, timeout=10):
        """
        Wait for element to be present

        Args:
            driver: WebDriver instance
            by: By locator type
            value: Locator value
            timeout: Timeout in seconds

        Returns:
            WebElement or None
        """
        try:
            element = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return element
        except TimeoutException:
            logger.warning(f"Timeout waiting for element: {by}={value}")
            return None

    def safe_click(self, driver, element):
        """
        Safely click an element with retry

        Args:
            driver: WebDriver instance
            element: Element to click

        Returns:
            bool: True if click successful
        """
        try:
            # Try regular click
            element.click()
            return True
        except Exception as e:
            logger.warning(f"Regular click failed, trying JavaScript click: {e}")
            try:
                # Fallback to JavaScript click
                driver.execute_script("arguments[0].click();", element)
                return True
            except Exception as e2:
                logger.error(f"JavaScript click also failed: {e2}")
                return False

    def normalize_product_name(self, name):
        """
        Normalize product name for comparison

        Args:
            name: Product name

        Returns:
            str: Normalized name
        """
        if not name:
            return ""

        # Convert to lowercase
        normalized = name.lower()

        # Remove extra whitespace
        normalized = ' '.join(normalized.split())

        return normalized

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup resources"""
        self.close_driver()

    def __del__(self):
        """Destructor - ensure driver is closed"""
        self.close_driver()
