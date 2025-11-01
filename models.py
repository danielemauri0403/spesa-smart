"""
Database models for SpesaSmart application
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """User account model"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    supermarket_accounts = db.relationship('SupermarketAccount', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    shopping_lists = db.relationship('ShoppingList', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    orders = db.relationship('Order', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, password):
        """Hash and set user password"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Check if provided password matches hash"""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.email}>'


class SupermarketAccount(db.Model):
    """Supermarket account credentials (encrypted)"""
    __tablename__ = 'supermarket_accounts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    supermarket_name = db.Column(db.String(50), nullable=False)  # esselunga, ipercoop, etc.
    username_encrypted = db.Column(db.Text, nullable=False)
    password_encrypted = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_tested_at = db.Column(db.DateTime)
    test_status = db.Column(db.String(20))  # success, failed, pending

    def __repr__(self):
        return f'<SupermarketAccount {self.supermarket_name} for user {self.user_id}>'


class Product(db.Model):
    """Product catalog"""
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    brand = db.Column(db.String(100))
    category = db.Column(db.String(100))
    unit = db.Column(db.String(20))  # kg, l, pz
    normalized_name = db.Column(db.String(200), index=True)  # for fuzzy matching
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    prices = db.relationship('ProductPrice', backref='product', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Product {self.name}>'


class ProductPrice(db.Model):
    """Product prices from different supermarkets"""
    __tablename__ = 'product_prices'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    supermarket_name = db.Column(db.String(50), nullable=False, index=True)
    price = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float)  # e.g., €/kg
    in_stock = db.Column(db.Boolean, default=True)
    on_sale = db.Column(db.Boolean, default=False)
    sale_price = db.Column(db.Float)
    product_url = db.Column(db.String(500))
    scraped_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_effective_price(self):
        """Return sale price if on sale, otherwise regular price"""
        if self.on_sale and self.sale_price:
            return self.sale_price
        return self.price

    def __repr__(self):
        return f'<ProductPrice {self.product_id} at {self.supermarket_name}: €{self.price}>'


class ShoppingList(db.Model):
    """User shopping lists"""
    __tablename__ = 'shopping_lists'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    comparison_done = db.Column(db.Boolean, default=False)
    comparison_at = db.Column(db.DateTime)

    # Relationships
    items = db.relationship('ShoppingListItem', backref='shopping_list', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<ShoppingList {self.name}>'


class ShoppingListItem(db.Model):
    """Items in a shopping list"""
    __tablename__ = 'shopping_list_items'

    id = db.Column(db.Integer, primary_key=True)
    shopping_list_id = db.Column(db.Integer, db.ForeignKey('shopping_lists.id'), nullable=False)
    product_name = db.Column(db.String(200), nullable=False)
    quantity = db.Column(db.Float, nullable=False, default=1.0)
    unit = db.Column(db.String(20))
    matched_product_id = db.Column(db.Integer, db.ForeignKey('products.id'))

    def __repr__(self):
        return f'<ShoppingListItem {self.product_name} x{self.quantity}>'


class Order(db.Model):
    """Orders placed at supermarkets"""
    __tablename__ = 'orders'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    shopping_list_id = db.Column(db.Integer, db.ForeignKey('shopping_lists.id'))
    supermarket_name = db.Column(db.String(50), nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, sent, confirmed, delivered, failed
    order_reference = db.Column(db.String(100))  # Reference from supermarket
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sent_at = db.Column(db.DateTime)
    error_message = db.Column(db.Text)

    # Relationships
    items = db.relationship('OrderItem', backref='order', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Order {self.id} at {self.supermarket_name}: €{self.total_price}>'


class OrderItem(db.Model):
    """Items in an order"""
    __tablename__ = 'order_items'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    product_name = db.Column(db.String(200), nullable=False)  # Store name at time of order
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)

    # Relationship
    product = db.relationship('Product', backref='order_items')

    def __repr__(self):
        return f'<OrderItem {self.product_name} x{self.quantity}>'
