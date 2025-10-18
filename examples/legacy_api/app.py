#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Legacy Python 2 style API for user management.
This code uses old-style string formatting, dict methods, and lacks type hints.
"""

import json
from BaseHTTPServer import BaseHTTPRequestHandler, HTTPServer
import urlparse


class UserDatabase:
    """Simple in-memory user database."""

    def __init__(self):
        self.users = {
            1: {'id': 1, 'name': 'Alice Smith', 'email': 'alice@example.com'},
            2: {'id': 2, 'name': 'Bob Jones', 'email': 'bob@example.com'},
        }
        self.next_id = 3

    def get_all_users(self):
        """Returns all users."""
        return self.users.values()

    def get_user(self, user_id):
        """Get user by ID."""
        return self.users.get(user_id)

    def create_user(self, name, email):
        """Create a new user."""
        user = {
            'id': self.next_id,
            'name': name,
            'email': email
        }
        self.users[self.next_id] = user
        self.next_id += 1
        return user

    def update_user(self, user_id, name=None, email=None):
        """Update existing user."""
        if user_id not in self.users:
            return None

        if name is not None:
            self.users[user_id]['name'] = name
        if email is not None:
            self.users[user_id]['email'] = email

        return self.users[user_id]

    def delete_user(self, user_id):
        """Delete user by ID."""
        if user_id in self.users:
            del self.users[user_id]
            return True
        return False


db = UserDatabase()


class APIHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the user API."""

    def _send_response(self, status_code, data):
        """Send JSON response."""
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data))

    def do_GET(self):
        """Handle GET requests."""
        parsed_path = urlparse.urlparse(self.path)

        if parsed_path.path == '/users':
            users = list(db.get_all_users())
            self._send_response(200, {'users': users})

        elif parsed_path.path.startswith('/users/'):
            try:
                user_id = int(parsed_path.path.split('/')[-1])
                user = db.get_user(user_id)

                if user:
                    self._send_response(200, user)
                else:
                    self._send_response(404, {'error': 'User not found'})
            except ValueError:
                self._send_response(400, {'error': 'Invalid user ID'})

        else:
            self._send_response(404, {'error': 'Not found'})

    def do_POST(self):
        """Handle POST requests."""
        content_length = int(self.headers.getheader('Content-Length', 0))
        post_data = self.rfile.read(content_length)

        try:
            data = json.loads(post_data)
            name = data.get('name')
            email = data.get('email')

            if not name or not email:
                self._send_response(400, {'error': 'Name and email required'})
                return

            user = db.create_user(name, email)
            self._send_response(201, user)

        except Exception as e:
            self._send_response(400, {'error': str(e)})

    def log_message(self, format, *args):
        """Suppress default logging."""
        pass


def run_server(port=8080):
    """Start the HTTP server."""
    server_address = ('', port)
    httpd = HTTPServer(server_address, APIHandler)
    print 'Starting server on port %s...' % port
    httpd.serve_forever()


if __name__ == '__main__':
    run_server()
