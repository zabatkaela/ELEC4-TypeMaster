"""Public, read-only project evidence; never execute or serve baseline source."""
import json
import struct
from pathlib import Path
from flask import Blueprint, abort, render_template, send_from_directory

evidence = Blueprint('evidence', __name__)
DOCS = Path(__file__).resolve().parents[1] / 'docs'
NAMES = {f'{phase}_{size}.png': f'{phase}/{phase}_{size}.png'
         for phase in ('before','after') for size in ('desktop','mobile')}

def dimensions(path):
    try:
        with path.open('rb') as f:
            header=f.read(24)
        if len(header)==24 and header[:8]==b'\x89PNG\r\n\x1a\n' and header[12:16]==b'IHDR':
            return struct.unpack('>II',header[16:24])
    except OSError:
        pass
    return None

@evidence.get('/architecture')
def architecture():
    return render_template('architecture.html')

@evidence.get('/compare')
def comparison():
    pairs=[]
    for size in ('desktop','mobile'):
        before,after=(f'{phase}_{size}.png' for phase in ('before','after'))
        b,a=(dimensions(DOCS/'screenshots'/NAMES[n]) for n in (before,after))
        pairs.append({'size':size,'before':before,'after':after,'b':b,'a':a,
                      'match':bool(b and a and b==a)})
    try:
        report=json.loads((DOCS/'comparison-results.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):
        report=None
    return render_template('compare.html',pairs=pairs,report=report)

@evidence.get('/comparison-image/<name>')
def image(name):
    if name not in NAMES:
        abort(404)
    return send_from_directory(DOCS/'screenshots',NAMES[name],mimetype='image/png')
