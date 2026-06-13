from flask import Flask, render_template, request, jsonify, send_file, Response
from datetime import datetime
from pathlib import Path
import base64, io, json, os, zipfile, uuid

BASE = Path(__file__).resolve().parent
DATA = BASE / 'data'
DRAWINGS = DATA / 'drawings'
ENTRIES = DATA / 'entries.json'

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024
app.config['JSON_AS_ASCII'] = False

for p in [DATA, DRAWINGS]:
    p.mkdir(parents=True, exist_ok=True)
if not ENTRIES.exists():
    ENTRIES.write_text('[]', encoding='utf-8')


def read_entries():
    try:
        return json.loads(ENTRIES.read_text(encoding='utf-8'))
    except Exception:
        return []


def write_entries(items):
    ENTRIES.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')


@app.get('/')
def index():
    return render_template('index.html')


@app.get('/health')
def health():
    return jsonify(ok=True, count=len(read_entries()))


@app.get('/api/config')
def config():
    return jsonify({
        'appName': 'Spazio delle emozioni',
        'sessionTimeoutSec': int(os.getenv('SESSION_TIMEOUT_SEC', '420')),
        'reviewPinEnabled': bool(int(os.getenv('REVIEW_PIN_ENABLED', '1'))),
        'reviewPinHint': os.getenv('REVIEW_PIN_HINT', 'PIN del reparto')
    })


@app.get('/api/entries')
def get_entries():
    return jsonify(read_entries())


@app.post('/api/entries')
def add_entry():
    payload = request.get_json(force=True, silent=False)
    if not payload.get('consent'):
        return jsonify(ok=False, error='Consenso richiesto'), 400

    etype = payload.get('type')
    entry = {
        'id': str(uuid.uuid4()),
        'type': etype,
        'createdAt': datetime.now().isoformat(timespec='seconds'),
        'approved': False,
        'consent': True,
    }

    if etype == 'pensiero':
        text = (payload.get('text') or '').strip()
        if not text:
            return jsonify(ok=False, error='Testo mancante'), 400
        entry['text'] = text[:600]

    elif etype == 'emozione':
        emotion = (payload.get('emotion') or '').strip()
        if not emotion:
            return jsonify(ok=False, error='Emozione mancante'), 400
        entry['emotion'] = emotion[:80]
        entry['note'] = (payload.get('note') or '').strip()[:300]

    elif etype == 'disegno':
        image = payload.get('image') or ''
        if not image.startswith('data:image/png;base64,'):
            return jsonify(ok=False, error='Immagine non valida'), 400
        raw = base64.b64decode(image.split(',', 1)[1])
        fname = f"drawing-{entry['id']}.png"
        (DRAWINGS / fname).write_bytes(raw)
        entry['imageFile'] = fname
        entry['imageUrl'] = f'/drawings/{fname}'
    else:
        return jsonify(ok=False, error='Tipo non supportato'), 400

    items = read_entries()
    items.insert(0, entry)
    write_entries(items)
    return jsonify(ok=True, entry=entry)


@app.post('/api/entries/<entry_id>/toggle-approve')
def toggle_approve(entry_id):
    items = read_entries()
    for item in items:
        if item['id'] == entry_id:
            item['approved'] = not bool(item.get('approved'))
            write_entries(items)
            return jsonify(ok=True, approved=item['approved'])
    return jsonify(ok=False, error='Voce non trovata'), 404


@app.delete('/api/entries/<entry_id>')
def delete_entry(entry_id):
    items = read_entries()
    kept = []
    deleted = None
    for item in items:
        if item['id'] == entry_id:
            deleted = item
        else:
            kept.append(item)
    if deleted is None:
        return jsonify(ok=False, error='Voce non trovata'), 404
    if deleted.get('imageFile'):
        p = DRAWINGS / deleted['imageFile']
        if p.exists():
            p.unlink()
    write_entries(kept)
    return jsonify(ok=True)


@app.get('/drawings/<filename>')
def get_drawing(filename):
    return send_file(DRAWINGS / filename)


@app.get('/api/export/json')
def export_json():
    data = json.dumps(read_entries(), ensure_ascii=False, indent=2)
    return Response(data, mimetype='application/json', headers={'Content-Disposition': 'attachment; filename=emozioni-archivio.json'})


@app.get('/api/export/zip')
def export_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('entries.json', json.dumps(read_entries(), ensure_ascii=False, indent=2))
        for img in DRAWINGS.glob('*.png'):
            zf.write(img, arcname=f'drawings/{img.name}')
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name='emozioni-archivio.zip', mimetype='application/zip')


if __name__ == '__main__':
    app.run(host=os.getenv('HOST', '0.0.0.0'), port=int(os.getenv('PORT', '8080')), debug=False)