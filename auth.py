
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os
from datetime import datetime, timedelta, time

app = Flask(__name__)
app.secret_key = 'votre_cle_secrete_a_modifier'
DATABASE = 'users.db'


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if not os.path.exists(DATABASE):
        conn = get_db_connection()
        conn.execute('''CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )''')
        conn.execute('''CREATE TABLE game_registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            registration_date TEXT NOT NULL,
            eliminated INTEGER DEFAULT 0,
            duel_id INTEGER,
            round INTEGER DEFAULT 1,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')
        conn.execute('''CREATE TABLE duels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            registration_date TEXT NOT NULL,
            round INTEGER NOT NULL,
            player1_id INTEGER NOT NULL,
            player2_id INTEGER NOT NULL,
            winner_id INTEGER,
            game_type TEXT,
            played INTEGER DEFAULT 0,
            FOREIGN KEY(player1_id) REFERENCES users(id),
            FOREIGN KEY(player2_id) REFERENCES users(id),
            FOREIGN KEY(winner_id) REFERENCES users(id)
        )''')
        conn.commit()
        conn.close()
from datetime import datetime, timedelta

def get_next_monday():
    today = datetime.now()
    days_ahead = 0 - today.weekday() + 7  # 0=Monday
    if days_ahead <= 0:
        days_ahead += 7
    next_monday = today + timedelta(days=days_ahead)
    return next_monday.date()

@app.route('/register_game', methods=['GET', 'POST'])
def register_game():
    if 'user_id' not in session:
        flash('Vous devez être connecté pour vous inscrire au jeu.', 'danger')
        return redirect(url_for('login'))
    user_id = session['user_id']
    next_monday = get_next_monday()
    conn = get_db_connection()
    already = conn.execute('SELECT * FROM game_registrations WHERE user_id = ? AND registration_date = ?', (user_id, str(next_monday))).fetchone()
    count = conn.execute('SELECT COUNT(*) FROM game_registrations WHERE registration_date = ?', (str(next_monday),)).fetchone()[0]
    max_players = 16
    if request.method == 'POST' and not already and count < max_players:
        conn.execute('INSERT INTO game_registrations (user_id, registration_date) VALUES (?, ?)', (user_id, str(next_monday)))
        conn.commit()
        flash(f'Inscription au jeu du {next_monday} réussie!', 'success')
        conn.close()
        return redirect(url_for('profile'))
    elif request.method == 'POST' and count >= max_players:
        flash('Le nombre maximum de joueurs (16) est atteint pour cette partie.', 'danger')
    conn.close()
    return render_template('register_game.html', next_monday=next_monday, already=already, count=count, max_players=max_players)

@app.route('/')
def index():
    return redirect(url_for('login'))
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = generate_password_hash(password)
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, hashed_password))
            conn.commit()
            flash('Inscription réussie, connectez-vous!', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Nom d\'utilisateur déjà pris.', 'danger')
        finally:
            conn.close()


@app.route('/register_user', methods=['GET', 'POST'])
def register_user():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = generate_password_hash(password)
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, hashed_password))
            conn.commit()
            flash('Inscription réussie, connectez-vous!', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Nom d\'utilisateur déjà pris.', 'danger')
        finally:
            conn.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            flash('Connexion réussie!', 'success')
            return redirect(url_for('profile'))
        else:
            flash('Nom d\'utilisateur ou mot de passe incorrect.', 'danger')
    return render_template('login.html')

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    # Afficher si l'utilisateur est inscrit au prochain jeu
    user_id = session['user_id']
    next_monday = get_next_monday()
    conn = get_db_connection()
    registration = conn.execute('SELECT * FROM game_registrations WHERE user_id = ? AND registration_date = ?', (user_id, str(next_monday))).fetchone()
    count = conn.execute('SELECT COUNT(*) FROM game_registrations WHERE registration_date = ?', (str(next_monday),)).fetchone()[0]
    conn.close()
    return render_template('profile.html', next_monday=next_monday, registration=registration, count=count)

@app.route('/logout')
def logout():
    session.clear()
    flash('Déconnecté.', 'info')
    return redirect(url_for('login'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
