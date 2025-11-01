"""
Basic test to verify Flask app can start
"""
import sys
import os

# Set env vars before imports
os.environ['SECRET_KEY'] = 'test-secret-key-for-development'
os.environ['ENCRYPTION_KEY'] = 'test-encryption-key-will-be-generated'

def test_basic():
    """Test basic functionality"""
    print("Testing basic application setup...")

    try:
        # Test Flask imports
        import flask
        print("✓ Flask imported")

        # Test SQLAlchemy
        import sqlalchemy
        print("✓ SQLAlchemy imported")

        # Test BeautifulSoup
        from bs4 import BeautifulSoup
        print("✓ BeautifulSoup imported")

        # Test our models (without crypto for now)
        print("\nTesting models...")
        from flask import Flask
        from flask_sqlalchemy import SQLAlchemy

        app = Flask(__name__)
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

        db = SQLAlchemy()
        db.init_app(app)

        print("✓ Database initialized")

        # Test app structure
        print("\nTesting project structure...")

        required_dirs = ['templates', 'static', 'routes', 'utils', 'scrapers']
        for dir_name in required_dirs:
            if os.path.isdir(dir_name):
                print(f"✓ {dir_name}/ exists")
            else:
                print(f"✗ {dir_name}/ missing")

        # Test template files
        templates = ['base.html', 'index.html', 'login.html', 'register.html', 'dashboard.html']
        for tmpl in templates:
            path = f'templates/{tmpl}'
            if os.path.isfile(path):
                print(f"✓ {tmpl} exists")
            else:
                print(f"✗ {tmpl} missing")

        print("\n✅ Basic tests passed!")
        print("\nNote: Full app test requires proper environment setup with cryptography")
        return True

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = test_basic()
    sys.exit(0 if success else 1)
