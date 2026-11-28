from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

PASSAGE = "The quick brown fox jumps over the lazy dog. Practice every day to improve your typing speed and accuracy. Good typing skills are useful in school and at work."


def calculate_result(original, typed, seconds):
    correct = sum(a == b for a, b in zip(original, typed))
    wpm = round(len(typed) / 5 / (seconds / 60), 2)
    accuracy = round(correct / len(typed) * 100, 2) if typed else 0
    return {"wpm": wpm, "accuracy": accuracy}


@app.get('/')
def index():
    return render_template_string('''
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TypeMaster - Typing Trainer</title>
<style>
body { font-family: Arial, sans-serif; background: linear-gradient(135deg, #667eea, #764ba2); min-height: 100vh; margin: 0; display: flex; align-items: center; justify-content: center; }
.container { width: 85%; max-width: 780px; background: white; padding: 30px; border-radius: 15px; box-shadow: 0 10px 30px #0003; text-align: center; }
h1 { color: #6246aa; margin-top: 0; } p { color: #555; }
.stats { display: flex; justify-content: space-around; gap: 8px; margin: 20px 0; }
.stat { background: #f0ebff; padding: 14px; border-radius: 8px; flex: 1; }
.stat strong { display: block; font-size: 26px; color: #6246aa; }
.passage { background: #f5f5f5; text-align: left; padding: 18px; line-height: 1.7; border-radius: 8px; }
textarea { width: 100%; box-sizing: border-box; min-height: 120px; padding: 12px; font: inherit; margin: 15px 0; border: 1px solid #bbb; border-radius: 8px; }
button { background: #6246aa; color: white; border: 0; padding: 12px 25px; border-radius: 8px; cursor: pointer; margin: 4px; }
</style>
</head>
<body>
<main class="container">
<h1>TypeMaster</h1>
<p>Typing Speed and Accuracy Trainer</p>
<div class="stats">
<div class="stat"><strong id="timer">30</strong>Seconds</div>
<div class="stat"><strong id="wpm">0</strong>WPM</div>
<div class="stat"><strong id="accuracy">0%</strong>Accuracy</div>
</div>
<div class="passage" id="passage">{{ passage }}</div>
<textarea id="typed" placeholder="Start typing here..." aria-label="Typing input"></textarea>
<div><button id="finish">Finish Test</button><button id="restart">Restart</button></div>
<p id="message" aria-live="polite">Start typing to begin the timer.</p>
</main>
<script>
const typed = document.getElementById('typed');
let start = null, interval = null, finished = false;
const duration = 30;
typed.addEventListener('input', () => {
    if (start !== null || finished) return;
    start = Date.now();
    interval = setInterval(() => {
        const remaining = Math.max(0, duration - Math.floor((Date.now() - start) / 1000));
        document.getElementById('timer').textContent = remaining;
        if (remaining === 0) finish();
    }, 100);
});
async function finish() {
    if (finished || start === null) return;
    finished = true;
    clearInterval(interval);
    typed.disabled = true;
    const seconds = Math.max(1, Math.min(duration, (Date.now() - start) / 1000));
    try {
        const response = await fetch('/api/result', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({typed: typed.value, seconds: seconds})
        });
        if (!response.ok) throw new Error('Unable to calculate result');
        const result = await response.json();
        document.getElementById('wpm').textContent = result.wpm;
        document.getElementById('accuracy').textContent = result.accuracy + '%';
        document.getElementById('message').textContent = 'Test completed!';
    } catch (error) {
        document.getElementById('message').textContent = 'Unable to calculate result. Please restart.';
    }
}
document.getElementById('finish').addEventListener('click', finish);
document.getElementById('restart').addEventListener('click', () => location.reload());
</script>
</body>
</html>
''', passage=PASSAGE)


@app.post('/api/result')
def result():
    data = request.get_json()
    return jsonify(calculate_result(PASSAGE, data['typed'], data['seconds']))


if __name__ == '__main__':
    app.run()
