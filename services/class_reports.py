"""CSV reports from an authorized monthly snapshot; neutralize spreadsheet formulas."""
import csv
from io import StringIO


def safe_text(value):
    text = str(value)
    if text.lstrip().startswith(('=', '+', '-', '@')) or text.startswith(('\t', '\r', '\n')):
        return "'" + text
    return text


def monthly_csv(report, level, duration):
    out = StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow(['Month (UTC)', 'Difficulty', 'Duration (seconds)', 'Rank', 'Student', 'Timed tests',
                     'Average WPM', 'Average accuracy (%)', 'Previous WPM', 'Change WPM', 'Trend'])
    for row in report['students']:
        writer.writerow([report['month'], level, duration, row['rank'], safe_text(row['name']), row['tests'],
                         row['wpm'], row['accuracy'], row['previous_wpm'], row['change_wpm'], row['trend']])
    return '\ufeff' + out.getvalue()  # UTF-8 BOM for Excel on Windows
