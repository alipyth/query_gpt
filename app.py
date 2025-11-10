from flask import Flask, request, jsonify, render_template, send_file
import sqlite3
import os
from datetime import datetime, timedelta
import openai
import requests
import json
import re
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload size

if not os.path.exists('uploads'):
    os.makedirs('uploads')


def init_db():
    conn = sqlite3.connect('uber_data.db')
    cursor = conn.cursor()

    # Create tables
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trips (
            trip_id INTEGER PRIMARY KEY,
            driver_id INTEGER,
            city TEXT,
            pickup_time DATETIME,
            dropoff_time DATETIME,
            vehicle_type TEXT,
            status TEXT,
            fare REAL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS drivers (
            driver_id INTEGER PRIMARY KEY,
            name TEXT,
            city TEXT,
            vehicle_make TEXT,
            rating REAL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cities (
            city_id INTEGER PRIMARY KEY,
            city_name TEXT,
            country TEXT
        )
    ''')

    sample_trips = [
        (1, 101, 'Seattle', '2024-09-18 08:30:00', '2024-09-18 09:15:00', 'Tesla Model 3', 'Completed', 25.50),
        (2, 102, 'Seattle', '2024-09-18 10:00:00', '2024-09-18 10:30:00', 'Toyota Camry', 'Completed', 18.75),
        (3, 103, 'New York', '2024-09-18 12:15:00', '2024-09-18 12:45:00', 'Honda Civic', 'Cancelled', 0.00),
        (4, 101, 'Seattle', '2024-09-17 14:20:00', '2024-09-17 15:00:00', 'Tesla Model 3', 'Completed', 32.00),
        (5, 104, 'Los Angeles', '2024-09-18 16:45:00', '2024-09-18 17:30:00', 'BMW X5', 'Completed', 45.25)
    ]

    sample_drivers = [
        (101, 'John Smith', 'Seattle', 'Tesla', 4.9),
        (102, 'Sarah Johnson', 'Seattle', 'Toyota', 4.7),
        (103, 'Mike Davis', 'New York', 'Honda', 4.5),
        (104, 'Emily Wilson', 'Los Angeles', 'BMW', 4.8)
    ]

    sample_cities = [
        (1, 'Seattle', 'USA'),
        (2, 'New York', 'USA'),
        (3, 'Los Angeles', 'USA')
    ]

    cursor.executemany('INSERT OR REPLACE INTO trips VALUES (?, ?, ?, ?, ?, ?, ?, ?)', sample_trips)
    cursor.executemany('INSERT OR REPLACE INTO drivers VALUES (?, ?, ?, ?, ?)', sample_drivers)
    cursor.executemany('INSERT OR REPLACE INTO cities VALUES (?, ?, ?)', sample_cities)

    conn.commit()
    conn.close()


init_db()

def reset_database():
    try:
        conn = sqlite3.connect('uber_data.db')
        cursor = conn.cursor()

        # Drop all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()

        for table in tables:
            cursor.execute(f"DROP TABLE IF EXISTS {table[0]};")

        conn.commit()
        conn.close()
        return True
    except Exception as e:
        return str(e)


def get_schema(db_name='uber_data.db'):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    schema = {}

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()

    for table in tables:
        table_name = table[0]
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        schema[table_name] = [{'name': col[1], 'type': col[2]} for col in columns]

    conn.close()
    return schema


def execute_query(sql, db_name='uber_data.db'):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    try:
        cursor.execute(sql)
        results = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        conn.close()

        # Convert to list of dictionaries
        result_list = []
        for row in results:
            result_list.append(dict(zip(columns, row)))

        return result_list
    except Exception as e:
        conn.close()
        return {"error": str(e)}


def execute_sql_text(sql_text):
    try:
        conn = sqlite3.connect('uber_data.db')
        cursor = conn.cursor()

        # Split script into individual statements
        statements = sql_text.split(';')

        for statement in statements:
            statement = statement.strip()
            if statement:
                # Skip CREATE DATABASE and USE statements (not supported in SQLite)
                if statement.upper().startswith('CREATE DATABASE') or statement.upper().startswith('USE'):
                    continue
                # Replace MySQL-specific syntax with SQLite equivalents
                statement = statement.replace('AUTO_INCREMENT', '')
                statement = re.sub(r'ENUM\s*\([^)]*\)', 'TEXT', statement)  # Simplify ENUM handling
                statement = statement.replace('YEAR', 'INTEGER')
                statement = re.sub(r'CHECK\s*\([^)]*\)', '', statement)  # Remove complex CHECK constraints
                statement = statement.replace('DATETIME', 'TEXT')
                statement = statement.replace('TIMESTAMP', 'TEXT')
                statement = statement.replace('BIGINT', 'INTEGER')
                statement = statement.replace('TINYINT', 'INTEGER')
                statement = statement.replace('VARCHAR', 'TEXT')
                statement = statement.replace('DECIMAL(', 'REAL(')
                cursor.execute(statement)

        conn.commit()
        conn.close()
        return True
    except Exception as e:
        return str(e)


def call_ollama(prompt, model):
    try:
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={
                'model': model,
                'prompt': prompt,
                'stream': False
            }
        )
        response.raise_for_status()
        result = response.json()
        return result.get('response', '')
    except Exception as e:
        return f"Error calling Ollama: {str(e)}"


def call_openai(prompt, api_key, model):
    try:
        client = openai.OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a SQL expert. Convert natural language to SQL queries."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=500
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error calling OpenAI: {str(e)}"


def call_openrouter(prompt, api_key, model):
    try:
        response = requests.post(
            'https://openrouter.ai/api/v1/chat/completions',
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            },
            json={
                'model': model,
                'messages': [
                    {"role": "system", "content": "You are a SQL expert. Convert natural language to SQL queries."},
                    {"role": "user", "content": prompt}
                ],
                'temperature': 0.3,
                'max_tokens': 500
            }
        )
        response.raise_for_status()
        result = response.json()
        return result['choices'][0]['message']['content']
    except Exception as e:
        return f"Error calling OpenRouter: {str(e)}"


def generate_sql_with_llm(query, provider, api_key, model, db_name='uber_data.db'):
    schema = get_schema(db_name)

    # Create schema description
    schema_desc = "Database Schema:\n"
    for table_name, columns in schema.items():
        schema_desc += f"Table: {table_name}\n"
        for col in columns:
            schema_desc += f"  - {col['name']} ({col['type']})\n"
        schema_desc += "\n"

    prompt = f"""
{schema_desc}
User Query: {query}

Please generate a SQL query to answer the user's question. 
Return ONLY the SQL query without any explanation or markdown formatting.
"""

    if provider == 'ollama':
        return call_ollama(prompt, model)
    elif provider == 'openai':
        return call_openai(prompt, api_key, model)
    elif provider == 'openrouter':
        return call_openrouter(prompt, api_key, model)
    else:
        return "Invalid provider specified"


def execute_sql_file(filename):
    try:
        conn = sqlite3.connect('uber_data.db')
        cursor = conn.cursor()

        with open(filename, 'r', encoding='utf-8') as f:
            sql_script = f.read()
        statements = sql_script.split(';')

        for statement in statements:
            statement = statement.strip()
            if statement:
                if statement.upper().startswith('CREATE DATABASE') or statement.upper().startswith('USE'):
                    continue
                statement = statement.replace('AUTO_INCREMENT', '')
                re.sub(r'ENUM\s*\([^)]*\)', 'TEXT', statement)  # Simplify ENUM handling
                statement = statement.replace('YEAR', 'INTEGER')
                re.sub(r'CHECK\s*\([^)]*\)', '', statement)  # Remove complex CHECK constraints
                statement = statement.replace('DATETIME', 'TEXT')
                statement = statement.replace('TIMESTAMP', 'TEXT')
                statement = statement.replace('BIGINT', 'INTEGER')
                statement = statement.replace('TINYINT', 'INTEGER')
                statement = statement.replace('VARCHAR', 'TEXT')
                statement = statement.replace('DECIMAL(', 'REAL(')
                cursor.execute(statement)

        conn.commit()
        conn.close()
        return True
    except Exception as e:
        return str(e)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/settings')
def settings():
    return render_template('settings.html')


@app.route('/database')
def database():
    return render_template('database.html')


@app.route('/query', methods=['POST'])
def handle_query():
    data = request.get_json()
    user_query = data.get('query', '')
    provider = data.get('provider', 'ollama')
    api_key = data.get('api_key', '')
    model = data.get('model', 'llama3')
    db_name = data.get('db_name', 'uber_data.db')

    # Generate SQL using LLM
    sql_query = generate_sql_with_llm(user_query, provider, api_key, model, db_name)

    # Clean up the SQL query
    sql_query = sql_query.strip().strip('`').strip()
    if sql_query.lower().startswith('sql'):
        sql_query = sql_query[3:].strip()

    # Execute query
    results = execute_query(sql_query, db_name)

    return jsonify({
        'sql': sql_query,
        'results': results
    })


@app.route('/schema')
def get_schema_endpoint():
    db_name = request.args.get('db', 'uber_data.db')
    schema = get_schema(db_name)
    return jsonify(schema)


@app.route('/reset_database', methods=['POST'])
def reset_database_endpoint():
    result = reset_database()
    if result is True:
        return jsonify({'success': 'پایگاه داده با موفقیت بازنشانی شد'})
    else:
        return jsonify({'error': f'خطا در بازنشانی پایگاه داده: {result}'}), 500


@app.route('/upload_sql', methods=['POST'])
def upload_sql():
    if 'sql_file' not in request.files:
        return jsonify({'error': 'No file selected'}), 400

    file = request.files['sql_file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if file and file.filename.endswith('.sql'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # Execute the SQL file
        result = execute_sql_file(filepath)
        if result is True:
            return jsonify({'success': 'SQL file executed successfully'})
        else:
            return jsonify({'error': f'Error executing SQL file: {result}'}), 500
    else:
        return jsonify({'error': 'Invalid file type. Please upload a .sql file'}), 400


@app.route('/execute_sql_text', methods=['POST'])
def execute_sql_text_endpoint():
    data = request.get_json()
    sql_text = data.get('sql_text', '')

    if not sql_text:
        return jsonify({'error': 'No SQL text provided'}), 400

    # Execute the SQL text
    result = execute_sql_text(sql_text)
    if result is True:
        return jsonify({'success': 'SQL text executed successfully'})
    else:
        return jsonify({'error': f'Error executing SQL text: {result}'}), 500


@app.route('/databases')
def list_databases():
    # For now, we only have the default database
    databases = ['uber_data.db']

    # Add any uploaded databases
    if os.path.exists('uploads'):
        for file in os.listdir('uploads'):
            if file.endswith('.db'):
                databases.append(file)

    return jsonify(databases)


if __name__ == '__main__':
    app.run(debug=True)