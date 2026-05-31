from flask import Flask, request, jsonify
import requests
import base64
import os

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

HTML = open(os.path.join(os.path.dirname(__file__), 'static', 'index.html'), encoding='utf-8').read()

@app.route('/')
def index():
    return HTML

@app.route('/remove-bg', methods=['POST'])
def remove_bg():
    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400

    file = request.files['image']
    api_key = request.form.get('api_key', '').strip()

    if not api_key:
        return jsonify({'error': 'Please enter your remove.bg API key'}), 400

    allowed = {'png', 'jpg', 'jpeg', 'webp', 'bmp'}
    ext = file.filename.rsplit('.', 1)[-1].lower()
    if ext not in allowed:
        return jsonify({'error': f'Format not supported. Use: {", ".join(allowed)}'}), 400

    try:
        img_bytes = file.read()
        orig_b64 = base64.b64encode(img_bytes).decode('utf-8')
        ext_mime = 'jpeg' if ext in ['jpg', 'jpeg'] else ext
        response = requests.post(
            'https://api.remove.bg/v1.0/removebg',
            files={'image_file': img_bytes},
            data={'size': 'auto'},
            headers={'X-Api-Key': api_key},
        )
        if response.status_code == 200:
            result_b64 = base64.b64encode(response.content).decode('utf-8')
            return jsonify({
                'original': f'data:image/{ext_mime};base64,{orig_b64}',
                'result': f'data:image/png;base64,{result_b64}',
            })
        else:
            err = response.json().get('errors', [{}])[0].get('title', 'API error')
            return jsonify({'error': f'remove.bg error: {err}'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
