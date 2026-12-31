import jwt
import datetime
import hashlib
import hmac
import os
from functools import wraps
from flask import request, jsonify
from database.db_manager import query_db

_PLACEHOLDER_SECRETS = {
    "your_secret_key_here",
    "your_strong_random_secret_key",
}

# SHA-256 digest of a previously published default key (stored hashed so no secret literal remains in source).
_BLOCKED_KEY_HASHES = {
    "c90506b194f0365e7d32678a63e95d4f9a2363e84bae4344d746c27cd00936ed",
}

_MIN_SECRET_KEY_LENGTH = 32


def _load_secret_key():
    key = os.environ.get("SECRET_KEY", "").strip()
    key_hash = hashlib.sha256(key.encode("utf-8")).hexdigest() if key else ""
    is_blocked = any(hmac.compare_digest(key_hash, blocked) for blocked in _BLOCKED_KEY_HASHES)

    if not key or key.lower() in _PLACEHOLDER_SECRETS or is_blocked or len(key) < _MIN_SECRET_KEY_LENGTH:
        raise RuntimeError(
            "Missing or insecure SECRET_KEY configuration. "
            f"Set a strong random SECRET_KEY (at least {_MIN_SECRET_KEY_LENGTH} characters) in backend/.env (or your environment). "
            "You can generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
        )
    return key


SECRET_KEY = _load_secret_key()


def generate_token(user_id, email, is_admin):
    """
    Generate a JWT token that expires in 24 hours.
    """
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        'exp': now + datetime.timedelta(days=1),
        'iat': now,
        'sub': str(user_id),
        'email': email,
        'is_admin': is_admin
    }
    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm='HS256'
    )


def decode_token(token):
    """
    Decode a JWT token.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        return {
            'success': True,
            'user_id': payload['sub'],
            'email': payload['email'],
            'is_admin': payload['is_admin']
        }
    except jwt.ExpiredSignatureError:
        return {'success': False, 'message': 'Token has expired. Please log in again.'}
    except jwt.InvalidTokenError:
        return {'success': False, 'message': 'Invalid token. Please log in again.'}


def token_required(f):
    """
    Decorator to protect API routes, verifying the JWT token.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        # Check Authorization header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization'].strip()
            parts = auth_header.split()
            if len(parts) != 2 or parts[0].lower() != 'bearer':
                return jsonify({'message': 'Authorization header format must be Bearer <token>'}), 401
            token = parts[1]

        if not token:
            return jsonify({'message': 'Token is missing!'}), 401

        data = decode_token(token)
        if not data['success']:
            return jsonify({'message': data['message']}), 401

        # Check if user still exists in database
        current_user = query_db("SELECT id, name, email, is_admin FROM users WHERE id = ?", (data['user_id'],), one=True)
        if not current_user:
            return jsonify({'message': 'User no longer exists!'}), 401

        return f(current_user, *args, **kwargs)

    return decorated

def admin_required(f):
    """
    Decorator to restrict API routes to admin users only.
    """
    @wraps(f)
    def decorated(current_user, *args, **kwargs):
        if not current_user['is_admin']:
            return jsonify({'message': 'Admin privileges required!'}), 403
        return f(current_user, *args, **kwargs)
    return decorated
