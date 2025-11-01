"""
Shopping list and price comparison routes
"""
import logging
import re
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user
from models import db, ShoppingList, ShoppingListItem, SupermarketAccount, Product, ProductPrice
from utils.price_comparator import PriceComparator
from utils.order_optimizer import OrderOptimizer
from scrapers.esselunga_scraper import EsselungaScraper
from datetime import datetime
from threading import Thread

logger = logging.getLogger(__name__)

shopping_bp = Blueprint('shopping', __name__, url_prefix='/shopping')


def parse_shopping_list_text(text):
    """
    Parse shopping list text input

    Args:
        text: Multi-line text with products

    Returns:
        List of dictionaries with parsed items
    """
    items = []
    lines = text.strip().split('\n')

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Try to extract quantity and unit
        # Patterns: "2kg latte", "latte 2L", "3 mele", "pasta"
        item = {
            'product_name': line,
            'quantity': 1.0,
            'unit': 'pz'
        }

        # Match patterns like "2kg", "3l", "5 pz"
        qty_pattern = r'^(\d+(?:[.,]\d+)?)\s*(?:(kg|l|g|ml|pz|pezzi)\s+)?(.+)$'
        match = re.match(qty_pattern, line, re.IGNORECASE)

        if match:
            qty, unit, product = match.groups()
            item['quantity'] = float(qty.replace(',', '.'))
            item['product_name'] = product.strip()

            if unit:
                item['unit'] = unit.lower()
        else:
            # Try pattern "product 2kg"
            qty_pattern2 = r'^(.+?)\s+(\d+(?:[.,]\d+)?)\s*(kg|l|g|ml|pz|pezzi)?$'
            match2 = re.match(qty_pattern2, line, re.IGNORECASE)

            if match2:
                product, qty, unit = match2.groups()
                item['product_name'] = product.strip()
                item['quantity'] = float(qty.replace(',', '.'))

                if unit:
                    item['unit'] = unit.lower()

        items.append(item)

    return items


def scrape_product_async(scraper_class, product_name, results_list, index, config):
    """
    Scrape product in separate thread

    Args:
        scraper_class: Scraper class
        product_name: Product to search
        results_list: List to store results
        index: Index in results list
        config: Flask config
    """
    try:
        with scraper_class(config) as scraper:
            results = scraper.search_product(product_name)
            results_list[index] = results
    except Exception as e:
        logger.error(f"Error scraping {product_name}: {e}")
        results_list[index] = []


@shopping_bp.route('/dashboard')
@login_required
def dashboard():
    """User dashboard"""
    # Get recent shopping lists
    recent_lists = ShoppingList.query.filter_by(
        user_id=current_user.id
    ).order_by(ShoppingList.created_at.desc()).limit(5).all()

    # Get connected accounts
    accounts = SupermarketAccount.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).all()

    # Get recent orders count
    from models import Order
    recent_orders_count = Order.query.filter_by(
        user_id=current_user.id
    ).count()

    return render_template(
        'dashboard.html',
        recent_lists=recent_lists,
        accounts=accounts,
        recent_orders_count=recent_orders_count
    )


@shopping_bp.route('/list/new', methods=['GET', 'POST'])
@login_required
def new_list():
    """Create new shopping list"""
    if request.method == 'POST':
        list_name = request.form.get('name', '').strip()
        list_text = request.form.get('items_text', '').strip()

        if not list_name:
            list_name = f"Lista del {datetime.now().strftime('%d/%m/%Y')}"

        if not list_text:
            flash('Inserisci almeno un prodotto', 'error')
            return render_template('shopping_list.html')

        try:
            # Parse items
            parsed_items = parse_shopping_list_text(list_text)

            if not parsed_items:
                flash('Nessun prodotto valido trovato', 'error')
                return render_template('shopping_list.html')

            # Create shopping list
            shopping_list = ShoppingList(
                user_id=current_user.id,
                name=list_name
            )
            db.session.add(shopping_list)
            db.session.flush()  # Get ID

            # Add items
            for item_data in parsed_items:
                item = ShoppingListItem(
                    shopping_list_id=shopping_list.id,
                    product_name=item_data['product_name'],
                    quantity=item_data['quantity'],
                    unit=item_data['unit']
                )
                db.session.add(item)

            db.session.commit()

            flash(f'Lista "{list_name}" creata con {len(parsed_items)} prodotti', 'success')
            logger.info(f"Shopping list created: {shopping_list.id} with {len(parsed_items)} items")

            # Redirect to comparison
            return redirect(url_for('shopping.compare_prices', list_id=shopping_list.id))

        except Exception as e:
            db.session.rollback()
            logger.error(f"Error creating shopping list: {e}")
            flash('Errore durante la creazione della lista', 'error')
            return render_template('shopping_list.html')

    return render_template('shopping_list.html')


@shopping_bp.route('/list/<int:list_id>')
@login_required
def view_list(list_id):
    """View shopping list"""
    shopping_list = ShoppingList.query.get_or_404(list_id)

    if shopping_list.user_id != current_user.id:
        flash('Non autorizzato', 'error')
        return redirect(url_for('shopping.dashboard'))

    items = ShoppingListItem.query.filter_by(
        shopping_list_id=list_id
    ).all()

    return render_template(
        'shopping_list_view.html',
        shopping_list=shopping_list,
        items=items
    )


@shopping_bp.route('/list/<int:list_id>/compare')
@login_required
def compare_prices(list_id):
    """Compare prices for shopping list"""
    shopping_list = ShoppingList.query.get_or_404(list_id)

    if shopping_list.user_id != current_user.id:
        flash('Non autorizzato', 'error')
        return redirect(url_for('shopping.dashboard'))

    # Get active supermarket accounts
    active_accounts = SupermarketAccount.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).all()

    if not active_accounts:
        flash('Nessun account supermercato attivo. Configura almeno un account prima di confrontare i prezzi.', 'warning')
        return redirect(url_for('accounts.list_accounts'))

    available_supermarkets = [acc.supermarket_name for acc in active_accounts]

    # Get shopping list items
    items = ShoppingListItem.query.filter_by(
        shopping_list_id=list_id
    ).all()

    # Perform price comparison
    try:
        comparator = PriceComparator()

        # For now, use existing product data
        # In production, you would trigger scraping here
        comparison_results = comparator.compare_prices(items, available_supermarkets)

        # Optimize cart distribution
        optimizer = OrderOptimizer(current_app.config['MIN_ORDER_THRESHOLD'])
        optimized_cart = optimizer.optimize_cart(comparison_results)

        # Calculate savings
        savings = comparator.calculate_savings(comparison_results)

        # Mark list as compared
        shopping_list.comparison_done = True
        shopping_list.comparison_at = datetime.utcnow()
        db.session.commit()

        return render_template(
            'price_comparison.html',
            shopping_list=shopping_list,
            comparison_results=comparison_results,
            optimized_cart=optimized_cart,
            savings=savings,
            supermarkets=available_supermarkets
        )

    except Exception as e:
        logger.error(f"Error comparing prices: {e}")
        flash('Errore durante il confronto prezzi', 'error')
        return redirect(url_for('shopping.view_list', list_id=list_id))


@shopping_bp.route('/list/<int:list_id>/scrape', methods=['POST'])
@login_required
def scrape_prices(list_id):
    """
    Scrape fresh prices for shopping list (AJAX endpoint)

    Note: This runs scraping in background threads
    """
    shopping_list = ShoppingList.query.get_or_404(list_id)

    if shopping_list.user_id != current_user.id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403

    try:
        items = ShoppingListItem.query.filter_by(
            shopping_list_id=list_id
        ).all()

        # Get available scrapers
        scrapers_map = {
            'esselunga': EsselungaScraper,
            # Add others as implemented
        }

        # Scrape each product (simplified - in production use task queue)
        for item in items[:3]:  # Limit to first 3 for demo
            for supermarket, scraper_class in scrapers_map.items():
                try:
                    with scraper_class(current_app.config) as scraper:
                        results = scraper.search_product(item.product_name)

                        if results:
                            # Take best match
                            product_data = results[0]

                            # Find or create product
                            product = Product.query.filter_by(
                                name=product_data['name']
                            ).first()

                            if not product:
                                product = Product(
                                    name=product_data['name'],
                                    brand=product_data.get('brand'),
                                    unit=product_data.get('unit', 'pz')
                                )
                                db.session.add(product)
                                db.session.flush()

                            # Add/update price
                            price_entry = ProductPrice(
                                product_id=product.id,
                                supermarket_name=supermarket,
                                price=product_data['price'],
                                unit_price=product_data.get('unit_price'),
                                in_stock=product_data.get('in_stock', True),
                                on_sale=product_data.get('on_sale', False),
                                sale_price=product_data.get('sale_price'),
                                product_url=product_data.get('url')
                            )
                            db.session.add(price_entry)

                except Exception as e:
                    logger.error(f"Error scraping {item.product_name} from {supermarket}: {e}")

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Prezzi aggiornati con successo'
        })

    except Exception as e:
        logger.error(f"Error in scrape_prices: {e}")
        return jsonify({
            'success': False,
            'error': 'Errore durante l\'aggiornamento dei prezzi'
        })


@shopping_bp.route('/list/<int:list_id>/delete', methods=['POST'])
@login_required
def delete_list(list_id):
    """Delete shopping list"""
    shopping_list = ShoppingList.query.get_or_404(list_id)

    if shopping_list.user_id != current_user.id:
        flash('Non autorizzato', 'error')
        return redirect(url_for('shopping.dashboard'))

    try:
        db.session.delete(shopping_list)
        db.session.commit()

        flash('Lista eliminata', 'success')
        logger.info(f"Shopping list deleted: {list_id}")

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting shopping list: {e}")
        flash('Errore durante l\'eliminazione', 'error')

    return redirect(url_for('shopping.dashboard'))
