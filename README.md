# SpesaSmart 🛒

**Confronta prezzi di supermercati e ottimizza la spesa online**

SpesaSmart è un'applicazione web completa che ti permette di confrontare i prezzi dei principali supermercati della zona Treviglio-Caravaggio (Esselunga, IperCoop, Iperal, U2/Unes, Lidl) e ottimizzare automaticamente i tuoi ordini per massimizzare il risparmio.

## ✨ Caratteristiche Principali

- 🔍 **Confronto Prezzi Automatico**: Cerca automaticamente i prodotti su tutti i supermercati supportati
- 💰 **Ottimizzazione Intelligente**: Algoritmo che distribuisce i prodotti tra i supermercati per massimizzare il risparmio
- 🔐 **Sicurezza**: Crittografia end-to-end delle credenziali dei supermercati
- 📱 **Responsive Design**: Interfaccia moderna e mobile-friendly con Tailwind CSS
- 🚀 **Ordini Automatici**: Con il tuo consenso, invio automatico degli ordini ai supermercati
- 📊 **Statistiche e Storico**: Monitora i tuoi ordini e il risparmio nel tempo

## 🛠️ Stack Tecnologico

- **Backend**: Python 3.11+ con Flask
- **Database**: SQLite con SQLAlchemy ORM
- **Web Scraping**: BeautifulSoup4, Selenium
- **Sicurezza**: Flask-Login, cryptography
- **Frontend**: HTML5, Tailwind CSS, JavaScript vanilla

## 📋 Prerequisiti

- Python 3.11 o superiore
- pip (package manager Python)
- Chrome/Chromium (per web scraping con Selenium)

## 🚀 Installazione e Setup

### 1. Clona il Repository

```bash
git clone https://github.com/yourusername/spesa-smart.git
cd spesa-smart
```

### 2. Crea Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Installa Dipendenze

```bash
pip install -r requirements.txt
```

### 4. Configura Variabili d'Ambiente

Crea un file `.env` nella root del progetto:

```bash
cp .env.example .env
```

Modifica il file `.env` con le tue configurazioni:

```env
# Flask Configuration
SECRET_KEY=your-super-secret-key-here
FLASK_ENV=development

# Encryption Key (genera con: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
ENCRYPTION_KEY=your-encryption-key-here

# Database
DATABASE_URL=sqlite:///instance/spesa_smart.db

# Scraping Configuration
SCRAPING_TIMEOUT=30
SCRAPING_RETRY=3
RATE_LIMIT_DELAY=2
```

### 5. Genera Chiave di Crittografia

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copia l'output e aggiungilo al file `.env` come `ENCRYPTION_KEY`.

### 6. Avvia l'Applicazione

```bash
python app.py
```

L'applicazione sarà disponibile su `http://localhost:5000`

## 📖 Guida all'Uso

### 1. Registrazione

1. Vai su http://localhost:5000
2. Clicca su "Registrati"
3. Inserisci i tuoi dati (email, nome, password)
4. Conferma la registrazione

### 2. Configura Account Supermercati (Opzionale)

1. Vai su "Supermercati" nel menu
2. Aggiungi le credenziali dei tuoi account supermercati
3. Testa la connessione per verificare che funzioni
4. Le credenziali sono crittografate in modo sicuro

**Nota**: Puoi usare l'app anche senza account supermercati (solo confronto prezzi).

### 3. Crea Lista della Spesa

1. Clicca su "Nuova Lista"
2. Inserisci i prodotti (uno per riga)
3. Puoi specificare quantità: `2kg mele`, `latte 1L`, `3 pz detersivo`
4. Clicca su "Crea Lista e Confronta Prezzi"

### 4. Visualizza Confronto Prezzi

- Vedrai una tabella con i prezzi per ogni supermercato
- Il miglior prezzo per ogni prodotto è evidenziato in verde
- Ricevi suggerimenti per ottimizzare i carrelli
- Visualizza il risparmio totale stimato

### 5. Crea e Invia Ordini

1. Dalla pagina di confronto, clicca "Crea Ordini"
2. Gli ordini vengono creati automaticamente secondo l'ottimizzazione
3. Puoi inviarli manualmente ai supermercati dalla pagina "Ordini"

## 🏗️ Struttura del Progetto

```
spesa-smart/
├── app.py                      # Applicazione Flask principale
├── config.py                   # Configurazioni
├── models.py                   # Database models (SQLAlchemy)
├── requirements.txt            # Dipendenze Python
├── scrapers/                   # Web scraping modules
│   ├── __init__.py
│   ├── base_scraper.py        # Classe base scraper
│   └── esselunga_scraper.py   # Scraper Esselunga
├── routes/                     # Routes Flask
│   ├── __init__.py
│   ├── auth.py                # Autenticazione
│   ├── supermarket_accounts.py
│   ├── shopping.py            # Liste spesa
│   └── orders.py              # Gestione ordini
├── utils/                      # Utilities
│   ├── __init__.py
│   ├── encryption.py          # Crittografia
│   ├── price_comparator.py   # Logica confronto prezzi
│   └── order_optimizer.py    # Ottimizzazione carrelli
├── templates/                  # Template HTML
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── supermarket_accounts.html
│   ├── shopping_list.html
│   ├── price_comparison.html
│   ├── orders.html
│   └── errors/
│       ├── 404.html
│       └── 500.html
├── static/                     # File statici
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
└── instance/                   # Database (auto-generato)
    └── spesa_smart.db
```

## 🔧 Sviluppo

### Testing

```bash
# Avvia in modalità development
export FLASK_ENV=development
python app.py
```

### Database Migrations

Per resettare il database:

```bash
rm instance/spesa_smart.db
python app.py  # Ricrea automaticamente le tabelle
```

### Logging

I log sono configurati in `app.py`. In development, i log vengono stampati sulla console.

## 🚢 Deployment

### Deploy su Render.com

1. Crea un account su [Render.com](https://render.com)
2. Collega il repository GitHub
3. Crea un nuovo Web Service
4. Configura:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
5. Aggiungi variabili d'ambiente:
   - `SECRET_KEY`
   - `ENCRYPTION_KEY`
   - `FLASK_ENV=production`
6. Deploy!

### Deploy con Docker (Opzionale)

```bash
docker build -t spesa-smart .
docker run -p 5000:5000 spesa-smart
```

## ⚠️ Note Importanti

### Web Scraping

- Gli scraper sono implementati seguendo best practices (rate limiting, robots.txt)
- Alcuni siti potrebbero cambiare struttura: gli scraper potrebbero richiedere aggiornamenti
- Rispetta sempre i Terms of Service dei siti web target
- Lo scraping dovrebbe essere usato solo per uso personale

### Sicurezza

- Le password utente sono hashate con Werkzeug
- Le credenziali supermercati sono crittografate con Fernet (symmetric encryption)
- In produzione, usa HTTPS e configura correttamente SECRET_KEY e ENCRYPTION_KEY
- Non committare mai file `.env` o credenziali

### Performance

- Per alta scalabilità, considera:
  - Redis per caching prezzi
  - Celery per scraping asincrono
  - PostgreSQL invece di SQLite
  - Task queue per elaborazione background

## 🐛 Troubleshooting

### Errore: "ChromeDriver not found"

```bash
# Installa chromedriver manualmente o usa webdriver-manager (già incluso)
pip install webdriver-manager
```

### Errore: "Database locked"

SQLite può avere problemi con concorrenza. Per produzione, usa PostgreSQL.

### Scraper non funziona

1. Verifica che il sito target sia accessibile
2. Controlla i log per errori specifici
3. Il sito potrebbe aver cambiato struttura HTML
4. Aggiorna i selettori CSS in `scrapers/`

## 🤝 Contribuire

Contributi sono benvenuti! Per favore:

1. Fai fork del repository
2. Crea un branch per la tua feature (`git checkout -b feature/AmazingFeature`)
3. Commit delle modifiche (`git commit -m 'Add some AmazingFeature'`)
4. Push al branch (`git push origin feature/AmazingFeature`)
5. Apri una Pull Request

## 📝 TODO

- [ ] Implementare scrapers per altri supermercati (IperCoop, Iperal, U2, Lidl)
- [ ] Aggiungere cache Redis per prezzi
- [ ] Implementare task queue Celery
- [ ] Notifiche email per ordini completati
- [ ] Grafici trend prezzi nel tempo
- [ ] Export lista spesa PDF/Excel
- [ ] App mobile (React Native o Flutter)
- [ ] API REST per integrazioni esterne

## 📄 Licenza

Questo progetto è rilasciato sotto licenza MIT. Vedi file `LICENSE` per dettagli.

## 👨‍💻 Autore

Sviluppato con ❤️ per risparmiare sulla spesa!

## 🙏 Ringraziamenti

- Flask e l'ecosistema Python
- Tailwind CSS per il design
- Tutti i supermercati supportati

---

**Disclaimer**: Questo progetto è solo a scopo educativo. L'uso di web scraping deve rispettare i Terms of Service dei siti target e le leggi locali. Usa a tuo rischio e pericolo.
