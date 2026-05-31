from flask import Flask, request, jsonify
import requests
import base64
import os
from PIL import Image
import io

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
    bg_color = request.form.get('bg_color', 'transparent')

    # API key from environment variable — hidden from users
    api_key = os.environ.get('REMOVE_BG_API_KEY', '')
    if not api_key:
        return jsonify({'error': 'API key not configured on server'}), 500

    allowed = {'png', 'jpg', 'jpeg', 'webp', 'bmp'}
    ext = file.filename.rsplit('.', 1)[-1].lower()
    if ext not in allowed:
        return jsonify({'error': f'Format not supported. Use: {", ".join(allowed)}'}), 400

    try:
        img_bytes = file.read()
        ext_mime = 'jpeg' if ext in ['jpg', 'jpeg'] else ext
        orig_b64 = base64.b64encode(img_bytes).decode('utf-8')

        response = requests.post(
            'https://api.remove.bg/v1.0/removebg',
            files={'image_file': img_bytes},
            data={'size': 'auto'},
            headers={'X-Api-Key': api_key},
        )

        if response.status_code != 200:
            err = response.json().get('errors', [{}])[0].get('title', 'API error')
            return jsonify({'error': f'remove.bg: {err}'}), 400

        # If user wants a background color, composite it
        result_bytes = response.content
        if bg_color != 'transparent':
            fg = Image.open(io.BytesIO(result_bytes)).convert("RGBA")
            # parse hex color
            hex_color = bg_color.lstrip('#')
            r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
            background = Image.new('RGBA', fg.size, (r, g, b, 255))
            background.paste(fg, mask=fg.split()[3])
            final = background.convert('RGB')
            buf = io.BytesIO()
            final.save(buf, format='PNG')
            result_bytes = buf.getvalue()

        result_b64 = base64.b64encode(result_bytes).decode('utf-8')
        return jsonify({
            'original': f'data:image/{ext_mime};base64,{orig_b64}',
            'result': f'data:image/png;base64,{result_b64}',
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
