# Changelog

All notable changes to SpesaSmart will be documented in this file.

## [1.0.0] - 2024-11-01

### Added

#### Core Features
- ✨ Complete Flask web application for grocery price comparison
- 🔐 User authentication system (register, login, logout)
- 🛒 Shopping list creation and management
- 💰 Automatic price comparison across multiple supermarkets
- 🎯 Intelligent cart optimization algorithm
- 📊 Order management system
- 🔒 Encrypted storage of supermarket credentials

#### Supported Supermarkets
- Esselunga (full scraper implementation)
- IperCoop (ready for implementation)
- Iperal (ready for implementation)
- U2/Unes (ready for implementation)
- Lidl (ready for implementation)

#### User Interface
- 📱 Responsive design with Tailwind CSS
- 🎨 Modern, intuitive dashboard
- 📋 Easy shopping list input with smart parsing
- 📈 Visual price comparison tables
- 💡 Optimization recommendations

#### Technical Components
- **Backend**: Python 3.11+ with Flask
- **Database**: SQLAlchemy ORM with SQLite
- **Web Scraping**: BeautifulSoup4 + Selenium
- **Security**: Flask-Login + Cryptography (Fernet)
- **Frontend**: HTML5, Tailwind CSS, Vanilla JavaScript

#### Database Models
- User
- SupermarketAccount
- Product
- ProductPrice
- ShoppingList
- ShoppingListItem
- Order
- OrderItem

#### Utilities
- Price comparison engine with fuzzy matching
- Order optimizer with minimum threshold handling
- Credential encryption/decryption
- Base scraper class with retry logic and rate limiting

#### Documentation
- Complete README with installation guide
- QUICKSTART guide for rapid setup
- Demo data script for testing
- Deployment configurations (Render, Docker)
- Code comments and docstrings

### Security
- Password hashing with Werkzeug
- Symmetric encryption for supermarket credentials (Fernet)
- CSRF protection (Flask-WTF ready)
- Session security
- Input validation and sanitization

### Developer Experience
- Clean, modular code structure
- Comprehensive error handling
- Logging throughout application
- Test scripts for validation
- Docker support
- Environment variable configuration

## [Unreleased]

### Planned Features
- [ ] Additional supermarket scrapers
- [ ] Redis caching for prices
- [ ] Celery task queue for async scraping
- [ ] Email notifications
- [ ] Price history and trend graphs
- [ ] PDF/Excel export for shopping lists
- [ ] Mobile app
- [ ] REST API
- [ ] Multi-language support
- [ ] Product recommendations
- [ ] Coupon and deal alerts

### Known Issues
- Scrapers may need updates if websites change structure
- SQLite has concurrency limitations (use PostgreSQL for production)
- Some supermarket websites may block automated access
- Chrome/ChromeDriver required for Selenium scrapers

### Future Improvements
- [ ] Unit and integration tests
- [ ] Performance optimization
- [ ] Better error messages
- [ ] Admin dashboard
- [ ] Analytics and reporting
- [ ] Social features (shared lists)
- [ ] Recipe suggestions based on available products
