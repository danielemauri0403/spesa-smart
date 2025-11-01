"""
Demo data script - Populate database with sample products and prices
"""
import os
from datetime import datetime

# Set environment variables before imports
os.environ['SECRET_KEY'] = 'demo-secret-key'
os.environ['ENCRYPTION_KEY'] = 'demo-encryption-key-replace-in-production='

from app import create_app
from models import db, Product, ProductPrice

def populate_demo_data():
    """Populate database with demo data"""
    app = create_app()

    with app.app_context():
        print("Creating demo data...")

        # Sample products
        products_data = [
            {
                'name': 'Latte Parzialmente Scremato 1L',
                'brand': 'Parmalat',
                'category': 'Latticini',
                'unit': 'l',
                'prices': {
                    'esselunga': {'price': 1.29, 'on_sale': False},
                    'ipercoop': {'price': 1.35, 'on_sale': False},
                    'lidl': {'price': 1.19, 'on_sale': True, 'sale_price': 0.99}
                }
            },
            {
                'name': 'Pasta Barilla Penne 500g',
                'brand': 'Barilla',
                'category': 'Pasta',
                'unit': 'g',
                'prices': {
                    'esselunga': {'price': 1.49, 'on_sale': False},
                    'ipercoop': {'price': 1.45, 'on_sale': False},
                    'iperal': {'price': 1.39, 'on_sale': False}
                }
            },
            {
                'name': 'Mele Golden 1kg',
                'brand': None,
                'category': 'Frutta',
                'unit': 'kg',
                'prices': {
                    'esselunga': {'price': 2.49, 'on_sale': False},
                    'ipercoop': {'price': 2.39, 'on_sale': False},
                    'lidl': {'price': 1.99, 'on_sale': True, 'sale_price': 1.79}
                }
            },
            {
                'name': 'Olio Extravergine di Oliva 1L',
                'brand': 'Bertolli',
                'category': 'Condimenti',
                'unit': 'l',
                'prices': {
                    'esselunga': {'price': 8.99, 'on_sale': False},
                    'ipercoop': {'price': 9.49, 'on_sale': False},
                    'iperal': {'price': 8.79, 'on_sale': False}
                }
            },
            {
                'name': 'Caffè Lavazza Qualità Rossa 250g',
                'brand': 'Lavazza',
                'category': 'Caffè',
                'unit': 'g',
                'prices': {
                    'esselunga': {'price': 3.99, 'on_sale': True, 'sale_price': 3.49},
                    'ipercoop': {'price': 4.19, 'on_sale': False},
                    'u2': {'price': 3.89, 'on_sale': False}
                }
            },
            {
                'name': 'Pomodori Pelati 400g',
                'brand': 'Mutti',
                'category': 'Conserve',
                'unit': 'g',
                'prices': {
                    'esselunga': {'price': 1.19, 'on_sale': False},
                    'ipercoop': {'price': 1.29, 'on_sale': False},
                    'lidl': {'price': 0.99, 'on_sale': False}
                }
            },
            {
                'name': 'Yogurt Greco Naturale 500g',
                'brand': 'Fage',
                'category': 'Latticini',
                'unit': 'g',
                'prices': {
                    'esselunga': {'price': 2.99, 'on_sale': False},
                    'ipercoop': {'price': 3.19, 'on_sale': True, 'sale_price': 2.69},
                    'iperal': {'price': 2.89, 'on_sale': False}
                }
            },
            {
                'name': 'Detersivo Lavatrice Dash 20 lavaggi',
                'brand': 'Dash',
                'category': 'Pulizia',
                'unit': 'pz',
                'prices': {
                    'esselunga': {'price': 12.99, 'on_sale': True, 'sale_price': 9.99},
                    'ipercoop': {'price': 13.49, 'on_sale': False},
                    'u2': {'price': 12.49, 'on_sale': False}
                }
            },
            {
                'name': 'Riso Carnaroli 1kg',
                'brand': 'Scotti',
                'category': 'Cereali',
                'unit': 'kg',
                'prices': {
                    'esselunga': {'price': 3.49, 'on_sale': False},
                    'ipercoop': {'price': 3.69, 'on_sale': False},
                    'lidl': {'price': 2.99, 'on_sale': False}
                }
            },
            {
                'name': 'Biscotti Oro Saiwa 500g',
                'brand': 'Saiwa',
                'category': 'Biscotti',
                'unit': 'g',
                'prices': {
                    'esselunga': {'price': 2.79, 'on_sale': False},
                    'ipercoop': {'price': 2.89, 'on_sale': True, 'sale_price': 2.49},
                    'iperal': {'price': 2.69, 'on_sale': False}
                }
            }
        ]

        # Clear existing data
        ProductPrice.query.delete()
        Product.query.delete()
        db.session.commit()

        # Add products and prices
        for prod_data in products_data:
            product = Product(
                name=prod_data['name'],
                brand=prod_data['brand'],
                category=prod_data['category'],
                unit=prod_data['unit'],
                normalized_name=prod_data['name'].lower()
            )
            db.session.add(product)
            db.session.flush()

            # Add prices for each supermarket
            for supermarket, price_data in prod_data['prices'].items():
                price = ProductPrice(
                    product_id=product.id,
                    supermarket_name=supermarket,
                    price=price_data['price'],
                    in_stock=True,
                    on_sale=price_data.get('on_sale', False),
                    sale_price=price_data.get('sale_price'),
                    product_url=f'https://www.{supermarket}.it/products/{product.id}',
                    scraped_at=datetime.utcnow()
                )
                db.session.add(price)

            print(f"✓ Added: {product.name}")

        db.session.commit()
        print(f"\n✅ Demo data created successfully!")
        print(f"   - {len(products_data)} products")
        print(f"   - {ProductPrice.query.count()} prices")
        print("\nYou can now:")
        print("1. Create a shopping list")
        print("2. Compare prices")
        print("3. See optimized carts")

if __name__ == '__main__':
    populate_demo_data()
