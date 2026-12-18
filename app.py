from flask import Flask, render_template, request, jsonify
import sqlite3

app = Flask(__name__, template_folder='.')
DB_NAME = 'tasks.db'

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                course TEXT DEFAULT 'General',
                due_date TEXT,
                priority TEXT DEFAULT 'Medium',
                completed INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                tag TEXT DEFAULT 'General',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Real courses & schedule (auto-seeded if DB is empty)
        if conn.execute('SELECT COUNT(*) FROM tasks').fetchone()[0] == 0:
            conn.executemany(
                'INSERT INTO tasks (title, course, due_date, priority, completed) VALUES (?, ?, ?, ?, ?)',
                [
                    # Cloud Computing (DS307)
                    ('Cloud Project Discussion (9:00 AM)', 'Cloud Computing', '2026-12-21', 'High', 0),
                    ('Cloud Full-Syllabus Quiz (20 Marks)', 'Cloud Computing', '2026-12-24', 'High', 0),
                    ('Deploy CloudTask App on AWS EC2', 'Cloud Computing', '2026-12-18', 'High', 1),
                    ('Configure Security Group Port 5000', 'Cloud Computing', '2026-12-18', 'Medium', 1),

                    # Introduction to Cyber-Security (CB304)
                    ('Practical Quiz (1st Period)', 'Introduction to Cyber-Security', '2026-12-22', 'High', 0),
                    ('Review Windows/VM Lab Security Basics', 'Introduction to Cyber-Security', '2026-12-20', 'Medium', 1),

                    # Computer Architecture (CB302)
                    ('Practical Quiz (3rd Period - 12:00 PM)', 'Computer Architecture', '2026-12-22', 'High', 0),
                    ('Practice x86 Assembly Loops & Registers', 'Computer Architecture', '2026-12-20', 'Medium', 1),

                    # Cryptography (CB303)
                    ('Practical Quiz (Last Period - 1:30 PM)', 'Cryptography', '2026-12-22', 'High', 0),
                    ('Review AES, XOR & Finite Fields GF(2^8)', 'Cryptography', '2026-12-19', 'Medium', 0),

                    # Computer Networks (CB301)
                    ('Practical Exam (2nd Period - 11:30 AM)', 'Computer Networks', '2026-12-23', 'High', 0),
                    ('Complete Cisco Packet Tracer DHCP Lab', 'Computer Networks', '2026-12-19', 'Low', 1),

                    # Operations Research (STA301)
                    ('OR Project Discussion', 'Operations Research', '2026-12-23', 'High', 0),
                    ('Finalize OR Project Slides & Models', 'Operations Research', '2026-12-22', 'Medium', 0),
                ]
            )

        if conn.execute('SELECT COUNT(*) FROM notes').fetchone()[0] == 0:
            conn.executemany(
                'INSERT INTO notes (title, content, tag) VALUES (?, ?, ?)',
                [
                    ('Monday 9:00 AM - Cloud Demo', 'AWS EC2 t3.micro + Ubuntu + Security Group (Port 5000) + Flask + SQLite.\nExplain the 5 workspace views and live CRUD.', 'Cloud Computing'),
                    ('Tuesday Practical Schedule', '1st Period: Intro to Cyber-Security\n3rd Period (12:00 PM): Computer Architecture\nLast Period (1:30 PM): Cryptography', 'Schedule'),
                    ('Wednesday Schedule', '2nd Period (11:30 AM): Computer Networks Practical\nAlso on Wednesday: Operations Research (OR) Project Discussion.', 'Schedule'),
                    ('Thursday Big Quiz', 'Cloud Computing quiz — 20 marks covering the full syllabus. Start revising AWS services, VPC, EC2, Auto Scaling & Load Balancing.', 'Cloud Computing'),
                    ('Crypto Quick Revision', 'Focus on Euler totient, Fermat theorem, XOR operations, and AES irreducible polynomial m(x).', 'Cryptography'),
                    ('Architecture Quick Revision', 'Review x86 registers (eax, esi, ecx) and loop control structures before the 12:00 PM quiz.', 'Computer Architecture'),
                ]
            )

        conn.commit()

@app.route('/')
def index():
    return render_template('index.html')

# --- TASKS API ---
@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            'SELECT * FROM tasks ORDER BY completed ASC, CASE WHEN due_date = "" OR due_date IS NULL THEN 1 ELSE 0 END, due_date ASC, id DESC'
        ).fetchall()
        return jsonify([dict(row) for row in rows])

@app.route('/api/tasks', methods=['POST'])
def add_task():
    data = request.json
    title = data.get('title', '').strip()
    if not title:
        return jsonify({'error': 'Title is required'}), 400
    course = (data.get('course') or 'General').strip()
    due_date = data.get('due_date', '')
    priority = data.get('priority', 'Medium')
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.execute(
            'INSERT INTO tasks (title, course, due_date, priority) VALUES (?, ?, ?, ?)',
            (title, course, due_date, priority)
        )
        conn.commit()
        return jsonify({'id': cur.lastrowid}), 201

@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    data = request.json
    with sqlite3.connect(DB_NAME) as conn:
        if 'completed' in data and 'title' not in data:
            conn.execute('UPDATE tasks SET completed = ? WHERE id = ?', (1 if data['completed'] else 0, task_id))
        else:
            conn.execute(
                'UPDATE tasks SET title = ?, course = ?, due_date = ?, priority = ?, completed = COALESCE(?, completed) WHERE id = ?',
                (
                    data.get('title', '').strip(),
                    (data.get('course') or 'General').strip(),
                    data.get('due_date', ''),
                    data.get('priority', 'Medium'),
                    (1 if data['completed'] else 0) if 'completed' in data else None,
                    task_id
                )
            )
        conn.commit()
        return jsonify({'status': 'updated'})

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
        conn.commit()
        return jsonify({'status': 'deleted'})

# --- NOTES API ---
@app.route('/api/notes', methods=['GET'])
def get_notes():
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute('SELECT * FROM notes ORDER BY id DESC').fetchall()
        return jsonify([dict(row) for row in rows])

@app.route('/api/notes', methods=['POST'])
def add_note():
    data = request.json
    title = data.get('title', '').strip()
    content = data.get('content', '').strip()
    if not title or not content:
        return jsonify({'error': 'Title and content required'}), 400
    tag = (data.get('tag') or 'General').strip()
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.execute('INSERT INTO notes (title, content, tag) VALUES (?, ?, ?)', (title, content, tag))
        conn.commit()
        return jsonify({'id': cur.lastrowid}), 201

@app.route('/api/notes/<int:note_id>', methods=['DELETE'])
def delete_note(note_id):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute('DELETE FROM notes WHERE id = ?', (note_id,))
        conn.commit()
        return jsonify({'status': 'deleted'})

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=False)