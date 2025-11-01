# SpesaSmart - Guida Rapida

## Avvio Veloce

### 1. Installazione Dipendenze

```bash
pip install -r requirements.txt
```

**Nota**: Se riscontri errori con `cryptography`, assicurati di avere installati i requisiti di sistema:

```bash
# Ubuntu/Debian
sudo apt-get install build-essential libssl-dev libffi-dev python3-dev

# macOS
brew install openssl
```

### 2. Configura Ambiente

Crea file `.env`:

```bash
# Genera una chiave segreta
python -c "import secrets; print(f'SECRET_KEY={secrets.token_hex(32)}')" >> .env

# Genera chiave di crittografia
python -c "from cryptography.fernet import Fernet; print(f'ENCRYPTION_KEY={Fernet.generate_key().decode()}')" >> .env

# Aggiungi altre configurazioni
echo "FLASK_ENV=development" >> .env
echo "DATABASE_URL=sqlite:///instance/spesa_smart.db" >> .env
```

### 3. Avvia l'Applicazione

```bash
python app.py
```

L'app sarà disponibile su: http://localhost:5000

### 4. Primo Utilizzo

1. **Registrati**: Vai su http://localhost:5000 e clicca "Registrati"
2. **Crea account con**:
   - Email: test@example.com
   - Nome: Test User
   - Password: password123

3. **Aggiungi Account Supermercato** (opzionale):
   - Vai su "Supermercati"
   - Seleziona Esselunga
   - Inserisci credenziali (se hai un account)

4. **Crea Lista Spesa**:
   - Clicca "Nuova Lista"
   - Inserisci prodotti (uno per riga):
     ```
     latte intero 2L
     pasta barilla 500g
     2kg mele
     olio extravergine 1L
     ```
   - Clicca "Crea Lista e Confronta Prezzi"

5. **Visualizza Confronto**:
   - Vedi i prezzi confrontati
   - Controlla il risparmio stimato
   - Crea ordini ottimizzati

## Test Rapido

Esegui i test di base:

```bash
python test_basic.py
```

## Risoluzione Problemi Comuni

### "ModuleNotFoundError: No module named 'cryptography'"

```bash
pip install --upgrade cryptography
```

### "Database is locked"

Elimina e ricrea il database:

```bash
rm instance/spesa_smart.db
python app.py
```

### "ChromeDriver not found"

Il ChromeDriver si installa automaticamente con `webdriver-manager`. Se hai problemi:

```bash
pip install --upgrade webdriver-manager
```

### Port 5000 già in uso

Cambia porta in app.py:

```python
app.run(debug=True, host='0.0.0.0', port=8080)
```

## Modalità Sviluppo vs Produzione

### Sviluppo

```bash
export FLASK_ENV=development
python app.py
```

- Debug attivo
- Auto-reload su modifiche
- Errori dettagliati

### Produzione

```bash
export FLASK_ENV=production
gunicorn app:app
```

- Debug disattivato
- Performance ottimizzate
- Errori generici

## Prossimi Passi

1. Esplora il [README.md](README.md) per documentazione completa
2. Personalizza scrapers per i tuoi supermercati preferiti
3. Aggiungi feature avanzate (notifiche, grafici, etc.)

## Demo Dati

Per testare con dati di esempio senza scraping reale, puoi popolare il database:

```bash
python demo_data.py
```

Questo creerà:
- Prodotti di esempio
- Prezzi pre-caricati
- Confronti funzionanti

## Supporto

Per problemi o domande:
- Controlla la sezione Troubleshooting nel README
- Verifica i log dell'applicazione
- Apri una issue su GitHub
