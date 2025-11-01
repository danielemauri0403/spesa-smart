"""
Price comparison logic for shopping lists
"""
import logging
from fuzzywuzzy import fuzz
from datetime import datetime
from models import Product, ProductPrice, db

logger = logging.getLogger(__name__)


class PriceComparator:
    """Compare prices across supermarkets"""

    def __init__(self, fuzzy_threshold=75):
        """
        Initialize price comparator

        Args:
            fuzzy_threshold: Minimum fuzzy match score (0-100) to consider products as matching
        """
        self.fuzzy_threshold = fuzzy_threshold

    def find_best_match(self, search_name, available_products):
        """
        Find best matching product using fuzzy string matching

        Args:
            search_name: Product name to search for
            available_products: List of Product objects

        Returns:
            Best matching Product or None
        """
        if not available_products:
            return None

        best_match = None
        best_score = 0

        search_name_lower = search_name.lower().strip()

        for product in available_products:
            # Compare with product name
            score = fuzz.token_sort_ratio(search_name_lower, product.name.lower())

            # Boost score if brand matches (if brand is in search name)
            if product.brand and product.brand.lower() in search_name_lower:
                score = min(100, score + 10)

            if score > best_score and score >= self.fuzzy_threshold:
                best_score = score
                best_match = product

        return best_match

    def compare_prices(self, shopping_list_items, available_supermarkets):
        """
        Compare prices for shopping list items across supermarkets

        Args:
            shopping_list_items: List of ShoppingListItem objects
            available_supermarkets: List of supermarket names to compare

        Returns:
            Dictionary with comparison results:
            {
                'items': [
                    {
                        'list_item': ShoppingListItem,
                        'product': Product or None,
                        'prices': {
                            'supermarket_name': {
                                'price': float,
                                'unit_price': float,
                                'in_stock': bool,
                                'on_sale': bool,
                                'url': str
                            }
                        },
                        'best_price': {
                            'supermarket': str,
                            'price': float,
                            'savings': float
                        }
                    }
                ],
                'total_comparison': {
                    'supermarket_name': {
                        'total': float,
                        'available_items': int,
                        'missing_items': int
                    }
                },
                'best_overall': str  # supermarket name
            }
        """
        results = {
            'items': [],
            'total_comparison': {},
            'best_overall': None
        }

        # Initialize totals for each supermarket
        for supermarket in available_supermarkets:
            results['total_comparison'][supermarket] = {
                'total': 0.0,
                'available_items': 0,
                'missing_items': 0
            }

        # Compare each item
        for item in shopping_list_items:
            item_result = {
                'list_item': item,
                'product': None,
                'prices': {},
                'best_price': None
            }

            # Find matching products
            all_products = Product.query.filter(
                Product.name.ilike(f'%{item.product_name}%')
            ).all()

            matched_product = self.find_best_match(item.product_name, all_products)

            if matched_product:
                item_result['product'] = matched_product

                # Get prices for each supermarket
                for supermarket in available_supermarkets:
                    price_entry = ProductPrice.query.filter_by(
                        product_id=matched_product.id,
                        supermarket_name=supermarket
                    ).order_by(ProductPrice.scraped_at.desc()).first()

                    if price_entry and price_entry.in_stock:
                        effective_price = price_entry.get_effective_price()
                        total_price = effective_price * item.quantity

                        item_result['prices'][supermarket] = {
                            'price': effective_price,
                            'unit_price': price_entry.unit_price,
                            'in_stock': price_entry.in_stock,
                            'on_sale': price_entry.on_sale,
                            'url': price_entry.product_url,
                            'total': total_price
                        }

                        # Update supermarket totals
                        results['total_comparison'][supermarket]['total'] += total_price
                        results['total_comparison'][supermarket]['available_items'] += 1
                    else:
                        results['total_comparison'][supermarket]['missing_items'] += 1

                # Find best price for this item
                if item_result['prices']:
                    best_supermarket = min(
                        item_result['prices'].keys(),
                        key=lambda s: item_result['prices'][s]['total']
                    )
                    best_price = item_result['prices'][best_supermarket]['total']

                    # Calculate potential savings
                    worst_price = max(
                        item_result['prices'].values(),
                        key=lambda p: p['total']
                    )['total']

                    item_result['best_price'] = {
                        'supermarket': best_supermarket,
                        'price': best_price,
                        'savings': worst_price - best_price
                    }
            else:
                logger.warning(f"No matching product found for: {item.product_name}")
                # Mark as missing in all supermarkets
                for supermarket in available_supermarkets:
                    results['total_comparison'][supermarket]['missing_items'] += 1

            results['items'].append(item_result)

        # Determine best overall supermarket (lowest total with most items available)
        valid_supermarkets = [
            s for s in available_supermarkets
            if results['total_comparison'][s]['available_items'] > 0
        ]

        if valid_supermarkets:
            # Prefer supermarket with most items available, then by total price
            results['best_overall'] = min(
                valid_supermarkets,
                key=lambda s: (
                    -results['total_comparison'][s]['available_items'],
                    results['total_comparison'][s]['total']
                )
            )

        return results

    def calculate_savings(self, comparison_results):
        """
        Calculate potential savings by choosing best prices

        Args:
            comparison_results: Results from compare_prices()

        Returns:
            Dictionary with savings information
        """
        optimized_total = 0.0
        worst_case_total = 0.0
        items_with_options = 0

        for item_result in comparison_results['items']:
            if item_result['best_price']:
                optimized_total += item_result['best_price']['price']
                items_with_options += 1

                # Calculate worst case (highest price)
                if item_result['prices']:
                    worst_price = max(
                        item_result['prices'].values(),
                        key=lambda p: p['total']
                    )['total']
                    worst_case_total += worst_price

        total_savings = worst_case_total - optimized_total

        return {
            'optimized_total': optimized_total,
            'worst_case_total': worst_case_total,
            'total_savings': total_savings,
            'items_compared': items_with_options,
            'savings_percentage': (total_savings / worst_case_total * 100) if worst_case_total > 0 else 0
        }
