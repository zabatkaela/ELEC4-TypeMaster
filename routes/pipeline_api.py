from flask import Blueprint,current_app,g,jsonify,redirect,render_template,request,url_for
from services.dictionary import DictionaryError
from pipeline.runner import STAGES

pipeline_api = Blueprint('pipeline_api',__name__)

@pipeline_api.get('/pipeline')
def page():
    if not g.user:
        return redirect(url_for('auth.login'))
    return render_template('pipeline.html',stages=[s.name for s in STAGES],last=current_app.extensions['typing'].last_pipeline(g.user.id))

@pipeline_api.get('/api/pipeline-runs/latest')
def latest():
    if not g.user:
        return jsonify(error='Log in first.'),401
    return jsonify(current_app.extensions['typing'].last_pipeline(g.user.id))

@pipeline_api.get('/api/dictionary')
def dictionary():
    if not g.user:
        return jsonify(error='Log in first.'),401
    try:
        return jsonify(current_app.extensions['dictionary'].lookup(request.args.get('word','')))
    except DictionaryError as exc:
        return jsonify(error=str(exc)),exc.status

@pipeline_api.post('/api/pipeline-runs/simulate')
def simulate():
    if not g.user:
        return jsonify(error='Log in first.'),401
    from services.pipeline_demo import simulate as run_demo
    response=jsonify(run_demo())
    response.headers['Cache-Control']='private, no-store'
    return response
