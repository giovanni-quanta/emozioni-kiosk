# Spazio delle emozioni v3 (cloud)

## Avvio locale
pip install -r requirements.txt
python app.py

## URL
Apri il server su `http://HOST:8080/`

## Deploy cloud consigliato
- Render / Railway / Cloud Run / App Engine.
- Metti HTTPS davanti all'app.
- Proteggi l'area revisione con auth o PIN lato proxy.
- Usa un database o object storage se vuoi persistenza più robusta.

## Variabili d'ambiente
- `PORT`
- `HOST`
- `SESSION_TIMEOUT_SEC`
- `REVIEW_PIN_ENABLED`
- `REVIEW_PIN_HINT`

## Demo veloce
- Render: collega il repo GitHub e ottieni un URL `*.onrender.com`.
- Railway: collega il repo e genera un dominio pubblico dal pannello Networking.
- In alternativa puoi usare un tunnel temporaneo verso il server locale.