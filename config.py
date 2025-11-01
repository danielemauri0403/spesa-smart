"""
Configuration settings for SpesaSmart application
"""
import os
from cryptography.fernet import Fernet
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Base configuration"""

    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'

    # Database settings
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///instance/spesa_smart.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Encryption settings
    ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY')
    if not ENCRYPTION_KEY:
        # Generate a key for development (in production, this should be set as env var)
        ENCRYPTION_KEY = Fernet.generate_key().decode()
        print(f"WARNING: Using auto-generated encryption key. Set ENCRYPTION_KEY in .env for production!")
        print(f"Generated key: {ENCRYPTION_KEY}")

    # Scraping settings
    SCRAPING_TIMEOUT = int(os.environ.get('SCRAPING_TIMEOUT', 30))
    SCRAPING_RETRY = int(os.environ.get('SCRAPING_RETRY', 3))
    RATE_LIMIT_DELAY = int(os.environ.get('RATE_LIMIT_DELAY', 2))

    # Supermarket configuration
    SUPPORTED_SUPERMARKETS = ['esselunga', 'ipercoop', 'iperal', 'u2', 'lidl']

    # Order settings
    MIN_ORDER_THRESHOLD = 30.0  # Minimum order amount in euros


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    FLASK_ENV = 'development'


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    FLASK_ENV = 'production'
    # In production, ensure all sensitive vars are set
    if not os.environ.get('SECRET_KEY'):
        raise ValueError("SECRET_KEY must be set in production")
    if not os.environ.get('ENCRYPTION_KEY'):
        raise ValueError("ENCRYPTION_KEY must be set in production")


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
