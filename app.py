import os
import io
import json
import logging
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_file, render_template
from extractor import extract_from_pdf
from mapper import map_data, format_txt

load_dotenv(override=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

UPLOAD_FOLDER = '/tmp/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/process', methods=['POST'])
def process():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if not file.filename or not file.filename.lower().endswith('.pdf'):
        return jsonify({'error': 'Only PDF files are supported'}), 400

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(filepath)
    logger.info(f"Processing file: {file.filename}")

    try:
        # Step 1: Extract data using Claude AI
        extracted = extract_from_pdf(filepath)
        logger.info("Extraction complete")

        # Step 2: Map the extracted data
        mapped = map_data(extracted)
        logger.info("Mapping complete")

        # Step 3: Generate TXT content
        txt_content = format_txt(mapped)

        return jsonify({
            'success': True,
            'filename': file.filename,
            'extracted': extracted,
            'mapped': mapped,
            'txt_content': txt_content
        })

    except Exception as e:
        logger.error(f"Processing error: {e}", exc_info=True)
        return jsonify({'error': f'Processing failed: {str(e)}'}), 500
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)


@app.route('/download', methods=['POST'])
def download():
    data = request.json
    txt_content = data.get('txt_content', '')
    filename = data.get('filename', 'output').replace('.pdf', '') + '_mapped.txt'

    txt_bytes = io.BytesIO(txt_content.encode('utf-8'))
    txt_bytes.seek(0)

    return send_file(
        txt_bytes,
        mimetype='text/plain',
        as_attachment=True,
        download_name=filename
    )


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
