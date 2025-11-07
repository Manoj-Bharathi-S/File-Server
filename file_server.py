import http.server
import socketserver
import os
import io
import requests
import json
from email.parser import BytesParser
from email.policy import default
from typing import Tuple

# --- Configuration ---
PORT = 8000
DIRECTORY = "."
# The remote service endpoint you want to register files with
REMOTE_ENDPOINT = "http://127.0.0.1:5000/share" 
# Public API to get your external IP address
IP_API = "https://api.ipify.org?format=json"

# --- Helper Functions ---
def get_public_ip() -> str | None:
    """Fetches the external/public IP address of the machine."""
    try:
        response = requests.get(IP_API, timeout=5)
        response.raise_for_status()
        return response.json().get('ip')
    except requests.exceptions.RequestException as e:
        print(f"Warning: Could not determine public IP. Error: {e}")
        return None

def register_files(public_ip: str | None, port: int):
    """
    Sends the list of local files and the sharer's IP/Port to the remote endpoint.
    
    NOTE: The success of this function depends entirely on how the server at 
    REMOTE_ENDPOINT is configured to handle the incoming JSON data.
    """
    if not public_ip:
        print("Cannot register files without a public IP. Sharing is limited to local network.")
        return

    # Scan the current directory for files
    file_list = []
    for entry in os.listdir(DIRECTORY):
        if os.path.isfile(os.path.join(DIRECTORY, entry)):
            file_list.append({
                "name": entry,
                "size": os.path.getsize(os.path.join(DIRECTORY, entry)),
                "sharer_ip": public_ip,
                "sharer_port": port
            })

    registration_data = {
        "sharer_address": f"{public_ip}:{port}",
        "files": file_list
    }

    try:
        print(f"\nAttempting to register files with remote endpoint: {REMOTE_ENDPOINT}")
        # Send the data as JSON
        headers = {'Content-Type': 'application/json'}
        response = requests.post(REMOTE_ENDPOINT, json=registration_data, headers=headers, timeout=10)
        
        response.raise_for_status() # Raise exception for bad status codes (4xx or 5xx)
        
        print("✅ File registration successful.")
        print(f"Remote server responded: {response.text[:100]}...") # Print a snippet of the response
        
    except requests.exceptions.RequestException as e:
        print(f"❌ File registration failed. Ensure the remote endpoint is active.")
        print(f"Error details: {e}")


# --- Custom Handler Class (Same as before for local serving) ---
class SimpleFileHandler(http.server.SimpleHTTPRequestHandler):
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def _html_page_start(self) -> None:
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Python File Share Server</title>
            <style>...</style> </head>
        <body>
            <h1>Simple File Share Server (Port: {PORT})</h1>
            <p>Serving files from: <b>{os.path.abspath(DIRECTORY)}</b></p>
            
            <div class="upload-box">
                <h2>Upload File</h2>
                <form enctype="multipart/form-data" method="post" action="/upload">
                    <input type="file" name="file" required>
                    <br><br>
                    <input type="submit" value="Upload File">
                </form>
            </div>
            
            <h2>Directory Listing / Downloads (Local Access)</h2>
        """
        self.wfile.write(html_content.encode())
        
    def _html_page_end(self) -> None:
        self.wfile.write(b"</body></html>")

    def do_GET(self):
        if self.path == '/':
            self._html_page_start()
            self.list_directory(self.directory) # Correct way to list directory content
            self._html_page_end()
        else:
            super().do_GET()

    def do_POST(self):
        # Implementation of do_POST (file upload) remains the same as the previous response
        if self.path == '/upload':
            # ... (Omitted for brevity, use the robust implementation from the previous answer)
            pass 
        else:
            self.send_response(404)
            self.end_headers()


# --- Server Execution ---
def run_server():
    """Main function to set up and run the server."""
    class ThreadingSimpleServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
        pass

    try:
        # --- NEW: Get IP and Register Files ---
        public_ip = get_public_ip()
        register_files(public_ip, PORT)
        # -------------------------------------

        handler = SimpleFileHandler
        httpd = ThreadingSimpleServer(("", PORT), handler)

        print("-" * 50)
        print(f"Serving files from: {os.path.abspath(DIRECTORY)}")
        print(f"HTTP Server started on: http://0.0.0.0:{PORT}")
        print(f"Public IP Address: {public_ip if public_ip else 'Unknown'}")
        print("Press Ctrl+C to stop.")
        print("-" * 50)
        
        httpd.serve_forever()

    except KeyboardInterrupt:
        print("\nServer stopped by user.")
        httpd.shutdown()
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    run_server()