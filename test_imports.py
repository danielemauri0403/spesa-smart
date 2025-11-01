"""
Test script to verify all imports work correctly
"""
import sys

def test_imports():
    """Test all main imports"""
    print("Testing imports...")

    try:
        # Test config
        from config import config
        print("✓ Config imported")

        # Test models
        from models import db, User, SupermarketAccount, Product, ProductPrice
        from models import ShoppingList, ShoppingListItem, Order, OrderItem
        print("✓ Models imported")

        # Test utils
        from utils.encryption import CredentialEncryption
        from utils.price_comparator import PriceComparator
        from utils.order_optimizer import OrderOptimizer
        print("✓ Utils imported")

        # Test scrapers
        from scrapers.base_scraper import BaseScraper
        from scrapers.esselunga_scraper import EsselungaScraper
        print("✓ Scrapers imported")

        # Test routes
        from routes.auth import auth_bp
        from routes.supermarket_accounts import supermarket_accounts_bp
        from routes.shopping import shopping_bp
        from routes.orders import orders_bp
        print("✓ Routes imported")

        # Test app
        from app import create_app
        print("✓ App imported")

        print("\n✅ All imports successful!")
        return True

    except Exception as e:
        print(f"\n❌ Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = test_imports()
    sys.exit(0 if success else 1)
