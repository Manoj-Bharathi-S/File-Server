from flask import Flask, request, render_template_string, redirect, url_for

# Initialize Flask app
app = Flask(__name__)

# Dictionary to store file listings from sharers (IN-MEMORY STORAGE)
# WARNING: This data will be LOST every time the server restarts (which happens often on free/basic tiers).
# For a persistent application, you must switch to a database like PostgreSQL or Redis.
REGISTERED_FILES = {}

# --- HTML Templates ---
DOWNLOAD_PAGE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Shared Files</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .file-list { list-style: none; padding: 0; }
        .file-list li { margin-bottom: 10px; border-bottom: 1px dashed #ccc; padding-bottom: 5px; }
        .file-list a { text-decoration: none; color: #007bff; font-weight: bold; }
        .file-list a:hover { text-decoration: underline; }
        .details { font-size: 0.9em; color: #666; margin-left: 20px; }
    </style>
</head>
<body>
    <h1>Available Shared Files</h1>
    <p>Click a file to start the download. (The link will connect directly to the sharer's machine.)</p>
    
    {% if files %}
    <ul class="file-list">
        {% for unique_id, file in files.items() %}
        <li>
            <a href="http://{{ file.sharer_address }}/{{ file.file_name }}">{{ file.file_name }}</a> 
            <span class="details">
                (Size: {{ (file.size / 1024 / 1024)|round(2) }} MB)
                [Shared by: {{ file.sharer_address }}]
            </span>
        </li>
        {% endfor %}
    </ul>
    {% else %}
    <p>No files are currently registered for sharing.</p>
    {% endif %}

    <hr>
    <p>This endpoint is listening for file registration POST requests on /share.</p>
</body>
</html>
"""

# --- Flask Routes (No change required here) ---

@app.route('/share', methods=['POST'])
def register_files():
    if request.is_json:
        data = request.get_json()
        sharer_address = data.get('sharer_address')
        files = data.get('files', [])

        if not sharer_address:
            return {"status": "error", "message": "Missing sharer_address"}, 400

        global REGISTERED_FILES
        newly_registered_count = 0
        
        # In a real app, you might want to expire old files from this sharer before adding new ones
        
        for file in files:
            unique_id = f"{sharer_address}_{file['name']}"
            
            REGISTERED_FILES[unique_id] = {
                "sharer_address": sharer_address,
                "size": file['size'],
                "file_name": file['name']
            }
            newly_registered_count += 1
            
        return {
            "status": "success", 
            "message": f"Successfully registered {newly_registered_count} files from {sharer_address}.",
            "files_total": len(REGISTERED_FILES)
        }, 200
    
    return {"status": "error", "message": "Content-Type must be application/json"}, 415

@app.route('/', methods=['GET'])
def list_files():
    return render_template_string(DOWNLOAD_PAGE_HTML, files=REGISTERED_FILES)

@app.route('/clear', methods=['GET'])
def clear_all():
    global REGISTERED_FILES
    REGISTERED_FILES = {}
    return redirect(url_for('list_files'))


# --- Production Entry Point ---
# Render/Gunicorn will call this. We remove the hardcoded app.run() for deployment.
# The server will run on the port provided by the environment, which is handled by Gunicorn.
if __name__ == '__main__':
    # This block is only for running locally (useful for debugging)
    # The default host/port is fine for local testing.
    app.run(host='0.0.0.0', port=5000)