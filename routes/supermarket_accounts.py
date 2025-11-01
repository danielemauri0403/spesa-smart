"""
Supermarket accounts management routes
"""
import logging
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user
from models import db, SupermarketAccount
from utils.encryption import CredentialEncryption
from scrapers.esselunga_scraper import EsselungaScraper
from datetime import datetime

logger = logging.getLogger(__name__)

supermarket_accounts_bp = Blueprint('accounts', __name__, url_prefix='/accounts')


def get_scraper(supermarket_name, config=None):
    """
    Get scraper instance for supermarket

    Args:
        supermarket_name: Name of supermarket
        config: Flask config

    Returns:
        Scraper instance or None
    """
    scrapers = {
        'esselunga': EsselungaScraper,
        # Add other scrapers as implemented
        # 'ipercoop': IpercoopScraper,
        # 'iperal': IperalScraper,
        # 'u2': U2Scraper,
        # 'lidl': LidlScraper,
    }

    scraper_class = scrapers.get(supermarket_name)
    if scraper_class:
        return scraper_class(config)
    return None


@supermarket_accounts_bp.route('/')
@login_required
def list_accounts():
    """List user's supermarket accounts"""
    accounts = SupermarketAccount.query.filter_by(
        user_id=current_user.id
    ).all()

    # Get list of supported supermarkets
    supported = current_app.config['SUPPORTED_SUPERMARKETS']

    # Find which supermarkets don't have accounts yet
    connected_markets = [acc.supermarket_name for acc in accounts]
    available_markets = [m for m in supported if m not in connected_markets]

    return render_template(
        'supermarket_accounts.html',
        accounts=accounts,
        available_markets=available_markets
    )


@supermarket_accounts_bp.route('/add', methods=['POST'])
@login_required
def add_account():
    """Add new supermarket account"""
    supermarket_name = request.form.get('supermarket_name')
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')

    # Validation
    if not supermarket_name or supermarket_name not in current_app.config['SUPPORTED_SUPERMARKETS']:
        flash('Supermercato non valido', 'error')
        return redirect(url_for('accounts.list_accounts'))

    if not username or not password:
        flash('Inserisci username e password', 'error')
        return redirect(url_for('accounts.list_accounts'))

    # Check if account already exists
    existing = SupermarketAccount.query.filter_by(
        user_id=current_user.id,
        supermarket_name=supermarket_name
    ).first()

    if existing:
        flash(f'Account {supermarket_name} già presente', 'error')
        return redirect(url_for('accounts.list_accounts'))

    try:
        # Encrypt credentials
        encryptor = CredentialEncryption(current_app.config['ENCRYPTION_KEY'])
        encrypted_username, encrypted_password = encryptor.encrypt_credentials(
            username, password
        )

        # Create account
        account = SupermarketAccount(
            user_id=current_user.id,
            supermarket_name=supermarket_name,
            username_encrypted=encrypted_username,
            password_encrypted=encrypted_password,
            test_status='pending'
        )

        db.session.add(account)
        db.session.commit()

        flash(f'Account {supermarket_name} aggiunto con successo', 'success')
        logger.info(f"Supermarket account added: {supermarket_name} for user {current_user.id}")

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding supermarket account: {e}")
        flash('Errore durante l\'aggiunta dell\'account', 'error')

    return redirect(url_for('accounts.list_accounts'))


@supermarket_accounts_bp.route('/<int:account_id>/test', methods=['POST'])
@login_required
def test_account(account_id):
    """Test supermarket account credentials"""
    account = SupermarketAccount.query.get_or_404(account_id)

    # Verify ownership
    if account.user_id != current_user.id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403

    try:
        # Decrypt credentials
        encryptor = CredentialEncryption(current_app.config['ENCRYPTION_KEY'])
        username, password = encryptor.decrypt_credentials(
            account.username_encrypted,
            account.password_encrypted
        )

        # Get scraper
        scraper = get_scraper(account.supermarket_name, current_app.config)

        if not scraper:
            return jsonify({
                'success': False,
                'error': f'Scraper non disponibile per {account.supermarket_name}'
            })

        # Test login
        with scraper:
            success = scraper.login(username, password)

            account.last_tested_at = datetime.utcnow()
            account.test_status = 'success' if success else 'failed'
            db.session.commit()

            if success:
                logger.info(f"Account test successful: {account.supermarket_name}")
                return jsonify({
                    'success': True,
                    'message': 'Connessione riuscita!'
                })
            else:
                logger.warning(f"Account test failed: {account.supermarket_name}")
                return jsonify({
                    'success': False,
                    'error': 'Credenziali non valide'
                })

    except Exception as e:
        logger.error(f"Error testing account: {e}")
        account.test_status = 'failed'
        db.session.commit()

        return jsonify({
            'success': False,
            'error': 'Errore durante il test della connessione'
        })


@supermarket_accounts_bp.route('/<int:account_id>/toggle', methods=['POST'])
@login_required
def toggle_account(account_id):
    """Toggle account active status"""
    account = SupermarketAccount.query.get_or_404(account_id)

    if account.user_id != current_user.id:
        flash('Non autorizzato', 'error')
        return redirect(url_for('accounts.list_accounts'))

    try:
        account.is_active = not account.is_active
        db.session.commit()

        status = 'attivato' if account.is_active else 'disattivato'
        flash(f'Account {account.supermarket_name} {status}', 'success')

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error toggling account: {e}")
        flash('Errore durante l\'operazione', 'error')

    return redirect(url_for('accounts.list_accounts'))


@supermarket_accounts_bp.route('/<int:account_id>/delete', methods=['POST'])
@login_required
def delete_account(account_id):
    """Delete supermarket account"""
    account = SupermarketAccount.query.get_or_404(account_id)

    if account.user_id != current_user.id:
        flash('Non autorizzato', 'error')
        return redirect(url_for('accounts.list_accounts'))

    try:
        supermarket = account.supermarket_name
        db.session.delete(account)
        db.session.commit()

        flash(f'Account {supermarket} rimosso', 'success')
        logger.info(f"Account deleted: {supermarket} for user {current_user.id}")

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting account: {e}")
        flash('Errore durante l\'eliminazione', 'error')

    return redirect(url_for('accounts.list_accounts'))
