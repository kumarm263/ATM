from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
from fingerprint import match_fingerprints
import database

app = Flask(__name__)
app.secret_key = 'secret123'

UPLOAD_FOLDER = 'fingerprints'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        user_id = request.form['user_id']
        account_number = request.form['account_number']
        ifsc_code = request.form['ifsc_code']
        pin = request.form['pin']
        balance = request.form['balance']

        fingerprint = request.files['fingerprint']

        filepath = os.path.join(app.config['UPLOAD_FOLDER'], fingerprint.filename)
        fingerprint.save(filepath)

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()

        cursor.execute('''
        INSERT INTO users
        (username, user_id, account_number, ifsc_code, pin, balance, fingerprint_path)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''',
        (username, user_id, account_number, ifsc_code, pin, balance, filepath))

        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        user_id = request.form['user_id']
        pin = request.form['pin']

        fingerprint = request.files['fingerprint']

        login_path = os.path.join(
            app.config['UPLOAD_FOLDER'],
            'temp_' + fingerprint.filename
        )

        fingerprint.save(login_path)

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()

        cursor.execute(
            'SELECT * FROM users WHERE user_id=? AND pin=?',
            (user_id, pin)
        )

        user = cursor.fetchone()

        conn.close()

        if user:

            saved_fingerprint = user[7]

            matched = match_fingerprints(
                saved_fingerprint,
                login_path
            )

            if matched:
                session['user_id'] = user_id
                return redirect('/dashboard')

            else:
                return "Fingerprint does not match"

        else:
            return "Invalid User ID or PIN"

    return render_template('login.html')


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():

    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    # FETCH USER DATA
    cursor.execute(
        'SELECT * FROM users WHERE user_id=?',
        (user_id,)
    )

    user = cursor.fetchone()

    if request.method == 'POST':

        action = request.form['action']
        amount = float(request.form['amount'])

        # GET CURRENT BALANCE
        balance = user[6]

        # DEPOSIT
        if action == 'deposit':

            balance += amount

            cursor.execute(
                'INSERT INTO transactions (user_id, transaction_type, amount) VALUES (?, ?, ?)',
                (user_id, 'Deposit', amount)
            )

        # WITHDRAW
        elif action == 'withdraw':

            if balance >= amount:

                balance -= amount

                cursor.execute(
                    'INSERT INTO transactions (user_id, transaction_type, amount) VALUES (?, ?, ?)',
                    (user_id, 'Withdraw', amount)
                )

            else:
                conn.close()
                return "Insufficient Balance"

        # UPDATE BALANCE
        cursor.execute(
            'UPDATE users SET balance=? WHERE user_id=?',
            (balance, user_id)
        )

        conn.commit()

        # FETCH UPDATED USER DATA
        cursor.execute(
            'SELECT * FROM users WHERE user_id=?',
            (user_id,)
        )

        user = cursor.fetchone()

    # FETCH TRANSACTION HISTORY
    cursor.execute(
        'SELECT * FROM transactions WHERE user_id=? ORDER BY id DESC',
        (user_id,)
    )

    transactions = cursor.fetchall()

    conn.close()

    return render_template(
        'dashboard.html',
        user=user,
        transactions=transactions
    )

app.run(debug=True)