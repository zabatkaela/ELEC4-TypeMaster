"""Matplotlib charts using a non-interactive backend; no shared pyplot state."""
from io import BytesIO
from threading import Lock
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from services.analytics import AnalyticsError

_RENDER_LOCK = Lock()  # Matplotlib font/render caches are not thread-safe.
CHARTS = ('wpm', 'accuracy', 'errors')


def character_label(character):
    return {' ':'Space', '\n':'Enter', '\t':'Tab', '[extra]':'Extra'}.get(character, character)


def render_chart(report, metric):
    if metric not in CHARTS:
        raise AnalyticsError('Unknown chart.')
    with _RENDER_LOCK:
        figure = Figure(figsize=(7.4, 3.2), dpi=120, layout='constrained', facecolor='#fffdf8')
        canvas = FigureCanvasAgg(figure)
        try:
            ax = figure.add_subplot(111, facecolor='#fffdf8')
            ax.spines[['top', 'right']].set_visible(False)
            ax.tick_params(labelcolor='#364940', labelsize=9)
            ax.grid(axis='y', alpha=.18)
            ax.set_axisbelow(True)
            if metric == 'errors':
                entries = report['errors']
                if entries:
                    ax.bar([character_label(e['character']) for e in entries], [e['count'] for e in entries], color='#a15c35')
                    ax.set_ylabel('Errors')
                    ax.tick_params(axis='x', labelrotation=30)
                    ax.set_ylim(bottom=0)
                else:
                    ax.text(.5,.5,'No recorded character errors',ha='center',va='center',transform=ax.transAxes)
                    ax.set_axis_off()
            else:
                rows = report['history']
                if rows:
                    attempts = list(range(1,len(rows)+1))
                    ax.plot(attempts,[r[metric] for r in rows],color='#155e4c',marker='o',markersize=3,linewidth=2)
                    ax.set_xlabel('Attempt (oldest to newest)')
                    ax.set_ylabel('WPM' if metric == 'wpm' else 'Accuracy (%)')
                    ax.set_ylim(bottom=0,top=105 if metric=='accuracy' else None)
                    if len(rows)==1:
                        ax.set_xticks([1])
                    else:
                        step = max(1, (len(rows)-1)//5)
                        ax.set_xticks(sorted(set([1,len(rows),*range(1,len(rows)+1,step)])))
                else:
                    ax.text(.5,.5,'No matching attempts yet',ha='center',va='center',transform=ax.transAxes)
                    ax.set_axis_off()
            with BytesIO() as buffer:
                canvas.print_png(buffer)
                return buffer.getvalue()
        finally:
            figure.clear()
