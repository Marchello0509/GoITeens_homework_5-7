from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
import mimetypes
import pathlib
import sqlite3
import json

DB_NAME = 'playlist.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS songs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            song_name TEXT NOT NULL,
            artist TEXT NOT NULL,
            genre TEXT,
            release_year INTEGER
        )
    ''')
    conn.commit()
    conn.close()

def add_song(song_name, artist, genre, release_year):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO songs (song_name, artist, genre, release_year)
        VALUES (?, ?, ?, ?)
    ''', (song_name, artist, genre, release_year))
    conn.commit()
    conn.close()

def get_all_songs():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM songs')
    songs = cursor.fetchall()
    conn.close()
    return songs

class HttpHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        pr_url = urllib.parse.urlparse(self.path)
        if pr_url.path == '/':
            self.send_html_file('./html/index.html')
        elif pr_url.path == '/search':
            self.send_html_file('./html/search.html')
        elif pr_url.path == '/songs':
            self.send_json_songs()
        elif pathlib.Path().joinpath(pr_url.path[1:]).exists():
            self.send_static()
        else:
            self.send_html_file('./html/error.html', 404)

    def do_POST(self):
        pr_url = urllib.parse.urlparse(self.path)
        if pr_url.path == '/add':
            length = int(self.headers['Content-Length'])
            data = self.rfile.read(length)
            params = urllib.parse.parse_qs(data.decode())
            name = params.get('song_name', [''])[0]
            artist = params.get('artist', [''])[0]
            genre = params.get('genre', [''])[0]
            year = params.get('release_year', [''])[0]
            try:
                add_song(name, artist, genre, int(year))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'Success')
            except:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'Invalid data')

    def send_html_file(self, filename, status=200):
        self.send_response(status)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        try:
            with open(filename, 'rb') as file:
                try:
                    self.wfile.write(file.read())
                except BrokenPipeError:
                    pass
        except FileNotFoundError:
            if filename != 'error.html':
                self.send_html_file('error.html', 404)

    def send_static(self):
        self.send_response(200)
        mt = mimetypes.guess_type(self.path)
        if mt:
            self.send_header("Content-type", mt[0])
        else:
            self.send_header("Content-type", 'text/plain')
        self.end_headers()
        with open(f'.{self.path}', 'rb') as file:
            self.wfile.write(file.read())

    def send_json_songs(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        songs = get_all_songs()
        songs_list = [
            {"id": s[0], "song_name": s[1], "artist": s[2], "genre": s[3], "release_year": s[4]}
            for s in songs
        ]
        self.wfile.write(json.dumps(songs_list).encode())

def run(server_class=HTTPServer, handler_class=HttpHandler):
    init_db()
    server_address = ('', 8000)
    http = server_class(server_address, handler_class)
    try:
        print("Сервер запущено на http://localhost:8000")
        http.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер зупинено.")
        http.server_close()

if __name__ == '__main__':
    run()
