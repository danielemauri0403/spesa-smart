"""
SpesaSmart - Smart Grocery Shopping Price Comparison
Main Flask application
"""
import os
import logging
from flask import Flask, render_template, redirect, url_for
from flask_login import LoginManager, login_required, current_user
from config import config
from models import db, User

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app(config_name='default'):
    """
    Application factory

    Args:
        config_name: Configuration name ('development', 'production', or 'default')

    Returns:
        Flask app instance
    """
    app = Flask(__name__)

    # Load configuration
    env = os.environ.get('FLASK_ENV', 'development')
    app.config.from_object(config.get(env, config['default']))

    # Initialize extensions
    db.init_app(app)

    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Per favore effettua il login per accedere a questa pagina.'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Create database tables
    with app.app_context():
        db.create_all()
        logger.info("Database tables created")

    # Register blueprints
    from routes.auth import auth_bp
    from routes.supermarket_accounts import supermarket_accounts_bp
    from routes.shopping import shopping_bp
    from routes.orders import orders_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(supermarket_accounts_bp)
    app.register_blueprint(shopping_bp)
    app.register_blueprint(orders_bp)

    # Home route
    @app.route('/')
    def index():
        """Home page"""
        if current_user.is_authenticated:
            return redirect(url_for('shopping.dashboard'))
        return render_template('index.html')

    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        logger.error(f"Internal error: {error}")
        return render_template('errors/500.html'), 500

    # Template filters
    @app.template_filter('currency')
    def currency_filter(value):
        """Format value as currency"""
        if value is None:
            return "€ 0,00"
        return f"€ {value:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')

    @app.template_filter('supermarket_name')
    def supermarket_name_filter(value):
        """Format supermarket name"""
        names = {
            'esselunga': 'Esselunga',
            'ipercoop': 'IperCoop',
            'iperal': 'Iperal',
            'u2': 'U2/Unes',
            'lidl': 'Lidl'
        }
        return names.get(value, value.title())

    logger.info("SpesaSmart application initialized")
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
