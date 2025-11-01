"""
Web scraping modules for different supermarkets
"""
from .base_scraper import BaseScraper
from .esselunga_scraper import EsselungaScraper

# Import other scrapers as they are implemented
# from .ipercoop_scraper import IpercoopScraper
# from .iperal_scraper import IperalScraper
# from .u2_scraper import U2Scraper
# from .lidl_scraper import LidlScraper

__all__ = [
    'BaseScraper',
    'EsselungaScraper',
]
