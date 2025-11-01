"""
Order optimization logic to distribute products across supermarkets
"""
import logging

logger = logging.getLogger(__name__)


class OrderOptimizer:
    """Optimize shopping cart distribution across supermarkets"""

    def __init__(self, min_order_threshold=30.0):
        """
        Initialize order optimizer

        Args:
            min_order_threshold: Minimum order amount in euros
        """
        self.min_order_threshold = min_order_threshold

    def optimize_cart(self, comparison_results):
        """
        Optimize cart distribution across supermarkets

        Strategy:
        1. Start by assigning each product to the supermarket with best price
        2. Check if any supermarket cart is below minimum threshold
        3. If below threshold, redistribute items to meet minimum or consolidate to other markets
        4. Consider delivery costs if applicable

        Args:
            comparison_results: Results from PriceComparator.compare_prices()

        Returns:
            Dictionary with optimized cart distribution:
            {
                'carts': {
                    'supermarket_name': {
                        'items': [
                            {
                                'list_item': ShoppingListItem,
                                'product': Product,
                                'price': float,
                                'quantity': float,
                                'total': float
                            }
                        ],
                        'total': float,
                        'meets_minimum': bool
                    }
                },
                'total_cost': float,
                'total_savings': float,
                'recommendations': [str]  # List of optimization recommendations
            }
        """
        optimized = {
            'carts': {},
            'total_cost': 0.0,
            'total_savings': 0.0,
            'recommendations': []
        }

        # Phase 1: Assign each item to best price supermarket
        for item_result in comparison_results['items']:
            if not item_result['best_price'] or not item_result['prices']:
                continue

            best_supermarket = item_result['best_price']['supermarket']
            best_price_data = item_result['prices'][best_supermarket]

            # Initialize cart for supermarket if not exists
            if best_supermarket not in optimized['carts']:
                optimized['carts'][best_supermarket] = {
                    'items': [],
                    'total': 0.0,
                    'meets_minimum': False
                }

            # Add item to cart
            cart_item = {
                'list_item': item_result['list_item'],
                'product': item_result['product'],
                'price': best_price_data['price'],
                'quantity': item_result['list_item'].quantity,
                'total': best_price_data['total'],
                'on_sale': best_price_data.get('on_sale', False),
                'url': best_price_data.get('url')
            }

            optimized['carts'][best_supermarket]['items'].append(cart_item)
            optimized['carts'][best_supermarket]['total'] += best_price_data['total']

        # Phase 2: Check minimum order thresholds
        below_threshold_markets = []
        for supermarket, cart in optimized['carts'].items():
            if cart['total'] >= self.min_order_threshold:
                cart['meets_minimum'] = True
            else:
                below_threshold_markets.append(supermarket)

        # Phase 3: Handle carts below threshold
        if below_threshold_markets:
            for market in below_threshold_markets:
                cart = optimized['carts'][market]
                missing_amount = self.min_order_threshold - cart['total']

                optimized['recommendations'].append(
                    f"⚠️ {market.upper()}: Ordine di €{cart['total']:.2f} è sotto la soglia minima "
                    f"(€{self.min_order_threshold:.2f}). Mancano €{missing_amount:.2f}."
                )

                # Try to redistribute items to larger carts
                redistributed = self._try_redistribute(
                    market,
                    cart,
                    optimized['carts'],
                    comparison_results
                )

                if redistributed:
                    optimized['recommendations'].append(
                        f"✓ Prodotti di {market} redistribuiti ad altri supermercati per evitare ordini piccoli."
                    )

        # Calculate final totals
        optimized['total_cost'] = sum(cart['total'] for cart in optimized['carts'].values())

        # Calculate savings (compared to worst single-supermarket option)
        if comparison_results.get('total_comparison'):
            worst_total = max(
                data['total']
                for data in comparison_results['total_comparison'].values()
                if data['available_items'] > 0
            )
            optimized['total_savings'] = worst_total - optimized['total_cost']

        # Add general recommendations
        self._add_general_recommendations(optimized)

        return optimized

    def _try_redistribute(self, small_market, small_cart, all_carts, comparison_results):
        """
        Try to redistribute items from a small cart to larger ones

        Args:
            small_market: Name of supermarket with cart below threshold
            small_cart: Cart data for small market
            all_carts: All carts dictionary
            comparison_results: Original comparison results

        Returns:
            bool: True if redistribution successful
        """
        # Find alternative supermarkets for each item
        redistributed_items = []

        for item in small_cart['items']:
            # Find this item in comparison results
            item_comparison = next(
                (ir for ir in comparison_results['items']
                 if ir['list_item'].id == item['list_item'].id),
                None
            )

            if not item_comparison or not item_comparison['prices']:
                continue

            # Find alternative supermarkets (excluding current small market)
            alternatives = {
                market: price_data
                for market, price_data in item_comparison['prices'].items()
                if market != small_market and market in all_carts and all_carts[market]['meets_minimum']
            }

            if alternatives:
                # Choose best alternative
                best_alternative = min(alternatives.keys(), key=lambda m: alternatives[m]['total'])

                # Move item to alternative market
                redistributed_items.append((item, best_alternative, alternatives[best_alternative]))

        # Apply redistribution if we can move all or most items
        if len(redistributed_items) >= len(small_cart['items']) * 0.7:  # 70% threshold
            for item, new_market, new_price_data in redistributed_items:
                # Remove from small cart
                small_cart['items'].remove(item)
                small_cart['total'] -= item['total']

                # Add to new market cart
                new_item = {
                    'list_item': item['list_item'],
                    'product': item['product'],
                    'price': new_price_data['price'],
                    'quantity': item['quantity'],
                    'total': new_price_data['total'],
                    'on_sale': new_price_data.get('on_sale', False),
                    'url': new_price_data.get('url')
                }
                all_carts[new_market]['items'].append(new_item)
                all_carts[new_market]['total'] += new_price_data['total']

            return True

        return False

    def _add_general_recommendations(self, optimized):
        """Add general optimization recommendations"""

        num_markets = len([c for c in optimized['carts'].values() if c['items']])

        if num_markets > 3:
            optimized['recommendations'].append(
                f"💡 L'ordine è distribuito su {num_markets} supermercati. "
                "Valuta se consolidare alcuni acquisti per semplicità."
            )

        # Check for significant savings
        if optimized['total_savings'] > 10:
            optimized['recommendations'].append(
                f"💰 Risparmio stimato: €{optimized['total_savings']:.2f} rispetto al supermercato più caro!"
            )

        # Check for items on sale
        sale_items = sum(
            1 for cart in optimized['carts'].values()
            for item in cart['items']
            if item.get('on_sale')
        )

        if sale_items > 0:
            optimized['recommendations'].append(
                f"🎉 {sale_items} prodotti in offerta inclusi nell'ordine!"
            )

    def create_order_summary(self, optimized_cart):
        """
        Create a human-readable order summary

        Args:
            optimized_cart: Result from optimize_cart()

        Returns:
            Dictionary with summary data for display
        """
        summary = {
            'supermarkets': [],
            'total_items': 0,
            'total_cost': optimized_cart['total_cost'],
            'total_savings': optimized_cart['total_savings'],
            'can_proceed': True,
            'warnings': []
        }

        for supermarket, cart in optimized_cart['carts'].items():
            if not cart['items']:
                continue

            market_summary = {
                'name': supermarket,
                'items_count': len(cart['items']),
                'total': cart['total'],
                'meets_minimum': cart['meets_minimum'],
                'items': cart['items']
            }

            summary['supermarkets'].append(market_summary)
            summary['total_items'] += len(cart['items'])

            if not cart['meets_minimum']:
                summary['can_proceed'] = False
                summary['warnings'].append(
                    f"{supermarket}: sotto soglia minima di €{self.min_order_threshold}"
                )

        return summary
