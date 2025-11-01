"""
Authentication routes - login, logout, registration
"""
import logging
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if current_user.is_authenticated:
        return redirect(url_for('shopping.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        name = request.form.get('name', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validation
        errors = []

        if not email or '@' not in email:
            errors.append('Inserisci un indirizzo email valido')

        if not name:
            errors.append('Inserisci il tuo nome')

        if len(password) < 8:
            errors.append('La password deve contenere almeno 8 caratteri')

        if password != confirm_password:
            errors.append('Le password non corrispondono')

        # Check if user already exists
        if User.query.filter_by(email=email).first():
            errors.append('Questo indirizzo email è già registrato')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('register.html')

        # Create new user
        try:
            user = User(email=email, name=name)
            user.set_password(password)

            db.session.add(user)
            db.session.commit()

            flash('Registrazione completata! Ora puoi effettuare il login.', 'success')
            logger.info(f"New user registered: {email}")

            return redirect(url_for('auth.login'))

        except Exception as e:
            db.session.rollback()
            logger.error(f"Registration error: {e}")
            flash('Si è verificato un errore durante la registrazione. Riprova.', 'error')
            return render_template('register.html')

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if current_user.is_authenticated:
        return redirect(url_for('shopping.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)

        if not email or not password:
            flash('Inserisci email e password', 'error')
            return render_template('login.html')

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user, remember=remember)
            logger.info(f"User logged in: {email}")

            # Redirect to next page or dashboard
            next_page = request.args.get('next')
            if next_page and next_page.startswith('/'):
                return redirect(next_page)

            return redirect(url_for('shopping.dashboard'))
        else:
            flash('Email o password non corretti', 'error')
            return render_template('login.html')

    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """User logout"""
    logger.info(f"User logged out: {current_user.email}")
    logout_user()
    flash('Logout effettuato con successo', 'success')
    return redirect(url_for('index'))
