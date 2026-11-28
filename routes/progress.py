"""Student-only personal progress page, JSON report and chart endpoints."""
from io import BytesIO
from flask import Blueprint, current_app, g, jsonify, redirect, render_template, request, send_file, url_for
from services.analytics import AnalyticsError
from services.progress_charts import render_chart, CHARTS, character_label

progress = Blueprint('progress', __name__)


def report():
    return current_app.extensions['analytics'].report(g.user.id, request.args.get('mode','timed'),
        request.args.get('level','all'), request.args.get('duration','all'))


def api_denied():
    if not g.user:
        return jsonify(error='Log in first.'),401
    if g.user.role != 'student':
        return jsonify(error='Student account required.'),403
    return None


@progress.get('/student/progress')
def page():
    if not g.user:
        return redirect(url_for('auth.login'))
    if g.user.role != 'student':
        return 'Student account required.',403
    try:
        data=report()
        return render_template('progress.html', data=data, character_label=character_label)
    except AnalyticsError as exc:
        return render_template('progress.html', data=None, error=str(exc)),400


@progress.get('/api/progress')
def api():
    if (error := api_denied()) is not None:
        return error
    try:
        response=jsonify(report())
        response.headers['Cache-Control']='private, no-store'
        return response
    except AnalyticsError as exc:
        return jsonify(error=str(exc)),400


@progress.get('/student/progress/charts/<metric>.png')
def chart(metric):
    if (error := api_denied()) is not None:
        return error
    if metric not in CHARTS:
        return jsonify(error='Unknown chart.'),404
    try:
        data=render_chart(report(),metric)
        response=send_file(BytesIO(data),mimetype='image/png',max_age=0)
        response.headers['Cache-Control']='private, no-store'
        return response
    except AnalyticsError as exc:
        return jsonify(error=str(exc)),400
