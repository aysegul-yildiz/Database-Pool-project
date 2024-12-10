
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

@app.route('/login', methods =['GET', 'POST'])
def login():
    message = ''
    if request.method == 'POST' and 'username' in request.form and 'password' in request.form:
        username = request.form['username']
        password = request.form['password']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM User WHERE username = % s AND password = % s', (username, password, ))
        user = cursor.fetchone()
        if user:              
            session['loggedin'] = True
            session['userid'] = user['id']
            session['username'] = user['username']
            session['email'] = user['email']
            message = 'Logged in successfully!'
            return redirect(url_for('tasks'))
        else:
            message = 'Please enter correct email / password !'
    return render_template('login.html', message = message)


@app.route('/register', methods =['GET', 'POST'])
def register():
    message = ''
    if request.method == 'POST' and 'username' in request.form and 'password' in request.form and 'email' in request.form :
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM User WHERE username = % s', (username, ))
        account = cursor.fetchone()
        if account:
            message = 'Choose a different username!'
  
        elif not username or not password or not email:
            message = 'Please fill out the form!'

        else:
            cursor.execute('INSERT INTO User (id, username, email, password) VALUES (NULL, % s, % s, % s)', (username, email, password,))
            mysql.connection.commit()
            message = 'User successfully created!'

    elif request.method == 'POST':

        message = 'Please fill all the fields!'
    return render_template('register.html', message = message)

@app.route('/tasks', methods=['GET', 'POST'])
def tasks():
    # Check if the user is logged in
    if 'loggedin' not in session:
        return redirect(url_for('login'))
    
    # Get the logged-in user's ID
    user_id = session['userid']
    
    # Handle "Done" button functionality
    if request.method == 'POST' and 'done_task_id' in request.form:
        task_id = request.form['done_task_id']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('''
            UPDATE Task
            SET status = 'Done', completion_time = NOW()
            WHERE id = %s AND user_id = %s
        ''', (task_id, user_id))
        mysql.connection.commit()
    
    # Handle "Delete" button functionality
    if request.method == 'POST' and 'delete_task_id' in request.form:
        task_id = request.form['delete_task_id']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('''
            DELETE FROM Task
            WHERE id = %s AND user_id = %s
        ''', (task_id, user_id))
        mysql.connection.commit()
    
    # Fetch tasks for the user, sorted by deadline (most recent first)
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('''
        SELECT id, title, description, status, deadline, creation_time, completion_time, task_type
        FROM Task
        WHERE user_id = %s
        ORDER BY deadline ASC
    ''', (user_id,))
    tasks = cursor.fetchall()
    
    # Pass tasks to the template for rendering
    return render_template('tasks.html', tasks=tasks)


@app.route('/edit_task/<int:task_id>', methods=['GET', 'POST'])
def edit_task(task_id):
    if 'loggedin' not in session:
        return redirect(url_for('login'))

    # Fetch task details to pre-populate the form
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute('SELECT * FROM Task WHERE id = %s AND user_id = %s', (task_id, session['userid']))
    task = cursor.fetchone()

    if not task:
        return redirect(url_for('tasks'))

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        status = request.form['status']
        deadline = request.form['deadline']
        task_type = request.form['task_type']
        
        # Update the task details
        cursor.execute('''
            UPDATE Task
            SET title = %s, description = %s, status = %s, deadline = %s, task_type = %s
            WHERE id = %s AND user_id = %s
        ''', (title, description, status, deadline, task_type, task_id, session['userid']))
        mysql.connection.commit()
        
        return redirect(url_for('tasks'))
    
    # Get available task types
    cursor.execute('SELECT type FROM TaskType')
    task_types = cursor.fetchall()

    return render_template('edit_task.html', task=task, task_types=task_types)


@app.route('/create_task', methods=['GET', 'POST'])
def create_task():
    if 'loggedin' not in session:
        return redirect(url_for('login'))

    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    
    # Fetch available task types for the dropdown
    cursor.execute('SELECT type FROM TaskType')
    task_types = cursor.fetchall()

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        deadline = request.form['deadline']
        task_type = request.form['task_type']

        # Insert the new task into the database
        cursor.execute('''
            INSERT INTO Task (user_id, title, description, status, deadline, creation_time, completion_time, task_type)
            VALUES (%s, %s, %s, 'Todo', %s, NOW(), NULL, %s)
        ''', (session['userid'], title, description, deadline, task_type))
        mysql.connection.commit()

        return redirect(url_for('tasks'))

    return render_template('create_task.html', task_types=task_types)

@app.route('/logout')
def logout():
    session.clear()  # Clear all session data
    return redirect(url_for('login'))  # Redirect to the login page



@app.route('/analysis', methods=['GET', 'POST'])
def analysis():
    if 'loggedin' not in session:
        return redirect(url_for('login'))
    
    user_id = session['userid']
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    selected_analysis = None
    results = []

    if request.method == 'POST' and 'analysis_type' in request.form:
        selected_analysis = request.form['analysis_type']

        if selected_analysis == 'all_tasks':
            cursor.execute('''
                SELECT title, task_type, deadline, status
                FROM Task
                WHERE user_id = %s
                ORDER BY deadline ASC
            ''', (user_id,))
            results = cursor.fetchall()

        elif selected_analysis == 'completed_tasks':
            cursor.execute('''
                SELECT title, completion_time, 
                       TIMESTAMPDIFF(MINUTE, creation_time, completion_time) AS time_spent
                FROM Task
                WHERE user_id = %s AND status = 'Done'
                ORDER BY completion_time ASC
            ''', (user_id,))
            results = cursor.fetchall()

        elif selected_analysis == 'uncompleted_tasks':
            cursor.execute('''
                SELECT title, task_type, deadline
                FROM Task
                WHERE user_id = %s AND status != 'Done'
                ORDER BY deadline ASC
            ''', (user_id,))
            results = cursor.fetchall()

        elif selected_analysis == 'late_tasks':
            cursor.execute('''
                SELECT title,
                    TIMESTAMPDIFF(DAY, deadline, completion_time) AS days,
                    MOD(TIMESTAMPDIFF(HOUR, deadline, completion_time), 24) AS hours,
                    MOD(TIMESTAMPDIFF(MINUTE, deadline, completion_time), 60) AS minutes
                FROM Task
                WHERE user_id = %s AND status = 'Done' AND completion_time > deadline
            ''', (user_id,))
            results = cursor.fetchall()

        elif selected_analysis == 'completed_counts':
            cursor.execute('''
                SELECT task_type, COUNT(*) AS completed_count
                FROM Task
                WHERE user_id = %s AND status = 'Done'
                GROUP BY task_type
                ORDER BY completed_count DESC
            ''', (user_id,))
            results = cursor.fetchall()

    return render_template('analysis.html', selected_analysis=selected_analysis, results=results)





if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)
