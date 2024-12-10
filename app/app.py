
import re  
import os
from flask import Flask, render_template, request, redirect, url_for, session
from flask_mysqldb import MySQL
import MySQLdb.cursors

app = Flask(__name__)

app.secret_key = 'abcdefgh'
  
app.config['MYSQL_HOST'] = 'db'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'password'
app.config['MYSQL_DB'] = 'cs353hw4db'
  
mysql = MySQL(app)  

@app.route('/')

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST' and 'first_name' in request.form and 'password' in request.form:
        first_name = request.form['first_name']
        password = request.form['password']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM User WHERE first_name = %s', (first_name,))
        user = cursor.fetchone()
        
        if user:
            if user['password'] == password:  # Password validation
                session['loggedin'] = True
                session['userid'] = user['user_id']
                session['first_name'] = user['first_name']
                session['email'] = user['email']
                flash('Logged in successfully!', 'success')  # Success message
                return redirect(url_for('tasks'))
            else:
                flash('Incorrect password. Please try again.', 'danger')  # Incorrect password
        else:
            flash('User not found. Please check your first name.', 'danger')  # User does not exist
    return render_template('login.html')

# Register route
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST' and 'first_name' in request.form and 'surname' in request.form and 'password' in request.form and 'email' in request.form:
        first_name = request.form['first_name']
        surname = request.form['surname']
        password = request.form['password']
        email = request.form['email']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        # Check if the email already exists
        cursor.execute('SELECT * FROM User WHERE email = %s', (email,))
        account = cursor.fetchone()
        
        if account:
            flash('Email is already registered!', 'danger')  # Duplicate email error
        elif not first_name or not surname or not password or not email:
            flash('All fields are required!', 'danger')  # Missing fields
        else:
            # Insert the new user into the database
            cursor.execute('INSERT INTO User (first_name, surname, email, password) VALUES (%s, %s, %s, %s)', 
                           (first_name, surname, email, password,))
            mysql.connection.commit()
            flash('Registration successful! You can now log in.', 'success')  # Registration success
            return redirect(url_for('login'))
    return render_template('register.html')

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)
