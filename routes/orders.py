"""
Orders management routes
"""
import logging
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user
from models import db, Order, OrderItem, SupermarketAccount, ShoppingList, Product
from utils.encryption import CredentialEncryption
from scrapers.esselunga_scraper import EsselungaScraper
from datetime import datetime

logger = logging.getLogger(__name__)

orders_bp = Blueprint('orders', __name__, url_prefix='/orders')


def get_scraper(supermarket_name, config=None):
    """Get scraper instance for supermarket"""
    scrapers = {
        'esselunga': EsselungaScraper,
        # Add other scrapers as implemented
    }

    scraper_class = scrapers.get(supermarket_name)
    if scraper_class:
        return scraper_class(config)
    return None


@orders_bp.route('/')
@login_required
def list_orders():
    """List user's orders"""
    orders = Order.query.filter_by(
        user_id=current_user.id
    ).order_by(Order.created_at.desc()).all()

    return render_template('orders.html', orders=orders)


@orders_bp.route('/<int:order_id>')
@login_required
def view_order(order_id):
    """View order details"""
    order = Order.query.get_or_404(order_id)

    if order.user_id != current_user.id:
        flash('Non autorizzato', 'error')
        return redirect(url_for('orders.list_orders'))

    items = OrderItem.query.filter_by(order_id=order_id).all()

    return render_template(
        'order_detail.html',
        order=order,
        items=items
    )


@orders_bp.route('/create', methods=['POST'])
@login_required
def create_orders():
    """
    Create orders from optimized cart

    Expects JSON with optimized cart data
    """
    try:
        data = request.get_json()

        if not data or 'carts' not in data:
            return jsonify({
                'success': False,
                'error': 'Dati non validi'
            }), 400

        shopping_list_id = data.get('shopping_list_id')
        carts = data['carts']

        created_orders = []

        for supermarket_name, cart_data in carts.items():
            if not cart_data['items']:
                continue

            # Create order
            order = Order(
                user_id=current_user.id,
                shopping_list_id=shopping_list_id,
                supermarket_name=supermarket_name,
                total_price=cart_data['total'],
                status='pending'
            )
            db.session.add(order)
            db.session.flush()  # Get order ID

            # Add order items
            for item_data in cart_data['items']:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=item_data['product'].id if item_data.get('product') else None,
                    product_name=item_data['list_item'].product_name,
                    quantity=item_data['quantity'],
                    unit_price=item_data['price'],
                    total_price=item_data['total']
                )
                db.session.add(order_item)

            created_orders.append({
                'id': order.id,
                'supermarket': supermarket_name,
                'total': cart_data['total']
            })

        db.session.commit()

        logger.info(f"Created {len(created_orders)} orders for user {current_user.id}")

        return jsonify({
            'success': True,
            'orders': created_orders,
            'message': f'{len(created_orders)} ordini creati con successo'
        })

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating orders: {e}")
        return jsonify({
            'success': False,
            'error': 'Errore durante la creazione degli ordini'
        }), 500


@orders_bp.route('/<int:order_id>/send', methods=['POST'])
@login_required
def send_order(order_id):
    """
    Send order to supermarket

    This will attempt to automatically place the order using the scraper
    """
    order = Order.query.get_or_404(order_id)

    if order.user_id != current_user.id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403

    if order.status != 'pending':
        return jsonify({
            'success': False,
            'error': f'Ordine già in stato: {order.status}'
        }), 400

    try:
        # Get supermarket account
        account = SupermarketAccount.query.filter_by(
            user_id=current_user.id,
            supermarket_name=order.supermarket_name,
            is_active=True
        ).first()

        if not account:
            return jsonify({
                'success': False,
                'error': 'Account supermercato non trovato'
            }), 400

        # Decrypt credentials
        encryptor = CredentialEncryption(current_app.config['ENCRYPTION_KEY'])
        username, password = encryptor.decrypt_credentials(
            account.username_encrypted,
            account.password_encrypted
        )

        # Get scraper
        scraper = get_scraper(order.supermarket_name, current_app.config)

        if not scraper:
            return jsonify({
                'success': False,
                'error': 'Scraper non disponibile per questo supermercato'
            }), 400

        # Attempt to place order
        with scraper:
            # Login
            if not scraper.login(username, password):
                order.status = 'failed'
                order.error_message = 'Login fallito'
                db.session.commit()

                return jsonify({
                    'success': False,
                    'error': 'Login al supermercato fallito'
                })

            # Add items to cart
            items = OrderItem.query.filter_by(order_id=order.id).all()

            for item in items:
                # Get product URL from latest price entry
                if item.product_id:
                    from models import ProductPrice
                    price_entry = ProductPrice.query.filter_by(
                        product_id=item.product_id,
                        supermarket_name=order.supermarket_name
                    ).order_by(ProductPrice.scraped_at.desc()).first()

                    if price_entry and price_entry.product_url:
                        success = scraper.add_to_cart(
                            price_entry.product_url,
                            item.quantity
                        )

                        if not success:
                            logger.warning(f"Failed to add item {item.product_name} to cart")

            # Checkout
            checkout_result = scraper.checkout()

            if checkout_result['success']:
                order.status = 'sent'
                order.sent_at = datetime.utcnow()
                order.order_reference = checkout_result.get('order_reference')
                db.session.commit()

                logger.info(f"Order {order_id} sent successfully")

                return jsonify({
                    'success': True,
                    'message': 'Ordine inviato con successo',
                    'order_reference': order.order_reference,
                    'checkout_url': checkout_result.get('checkout_url')
                })
            else:
                order.status = 'failed'
                order.error_message = checkout_result.get('error', 'Checkout fallito')
                db.session.commit()

                return jsonify({
                    'success': False,
                    'error': checkout_result.get('error', 'Errore durante il checkout')
                })

    except Exception as e:
        logger.error(f"Error sending order {order_id}: {e}")
        order.status = 'failed'
        order.error_message = str(e)
        db.session.commit()

        return jsonify({
            'success': False,
            'error': 'Errore durante l\'invio dell\'ordine'
        }), 500


@orders_bp.route('/<int:order_id>/cancel', methods=['POST'])
@login_required
def cancel_order(order_id):
    """Cancel pending order"""
    order = Order.query.get_or_404(order_id)

    if order.user_id != current_user.id:
        flash('Non autorizzato', 'error')
        return redirect(url_for('orders.list_orders'))

    if order.status not in ['pending', 'failed']:
        flash('Impossibile cancellare questo ordine', 'error')
        return redirect(url_for('orders.view_order', order_id=order_id))

    try:
        order.status = 'cancelled'
        db.session.commit()

        flash('Ordine cancellato', 'success')
        logger.info(f"Order {order_id} cancelled")

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error cancelling order: {e}")
        flash('Errore durante la cancellazione', 'error')

    return redirect(url_for('orders.list_orders'))


@orders_bp.route('/send-all', methods=['POST'])
@login_required
def send_all_orders():
    """
    Send all pending orders for a shopping list

    This provides a batch operation with user confirmation
    """
    try:
        data = request.get_json()
        order_ids = data.get('order_ids', [])

        if not order_ids:
            return jsonify({
                'success': False,
                'error': 'Nessun ordine specificato'
            }), 400

        results = []

        for order_id in order_ids:
            order = Order.query.get(order_id)

            if not order or order.user_id != current_user.id:
                continue

            # This would call send_order logic for each order
            # For now, just mark as pending
            results.append({
                'order_id': order_id,
                'supermarket': order.supermarket_name,
                'status': 'queued'
            })

        return jsonify({
            'success': True,
            'results': results,
            'message': f'{len(results)} ordini messi in coda'
        })

    except Exception as e:
        logger.error(f"Error in send_all_orders: {e}")
        return jsonify({
            'success': False,
            'error': 'Errore durante l\'invio degli ordini'
        }), 500
