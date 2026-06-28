from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3

app = Flask(__name__)
CORS(app)  # هادي لي كتسمح للـ HTML يتصل بالباكند

# --- 1. دالة إنشاء قاعدة البيانات والجداول ---
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # جدول الحسابات (الأدمين والمؤسسات)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            etablissement_name TEXT NOT NULL
        )
    ''')
    
    # جدول الوجبات د كل نهار
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS repas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            etablissement_name TEXT NOT NULL,
            date_saisie TEXT NOT NULL,
            petit_dejeuner INTEGER NOT NULL,
            dejeuner INTEGER NOT NULL,
            diner INTEGER NOT NULL
        )
    ''')
    
    # زيادة حساب الأدمين وحساب مؤسسة تجريبي أوتوماتيكياً يلا مكانوش
    try:
        cursor.execute("INSERT INTO users (username, password, role, etablissement_name) VALUES ('admin', '1234', 'admin', 'Administration')")
        cursor.execute("INSERT INTO users (username, password, role, etablissement_name) VALUES ('sale', '1234', 'etablissement', 'Restauration Salé')")
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # يلا ديجا كاينين ما يعاودش يزيدهم
        
    conn.close()

# تشغيل الدالة باش تتصاوب الـ Database فالبلاصة
init_db()

# --- 2. رابط الـ Login الحقيقي ---
@app.route('/login', methods=['POST'])
def login():
    data = request.json
    user_input = data.get('username')
    pass_input = data.get('password')
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT role, etablissement_name FROM users WHERE username=? AND password=?", (user_input, pass_input))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return jsonify({"status": "success", "role": user[0], "etablissement_name": user[1]})
    return jsonify({"status": "error", "message": "Nom d'utilisateur ou mot de passe incorrect!"})

# --- 3. رابط إضافة مؤسسة جديدة من عند الأدمين ---
@app.route('/add_etablissement', methods=['POST'])
def add_etablissement():
    data = request.json
    name = data.get('etablissement_name')
    username = data.get('username')
    password = data.get('password')
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password, role, etablissement_name) VALUES (?, ?, 'direction', ?)", (username, password, name))
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": "Établissement ajouté avec succès !"})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"status": "error", "message": "Ce nom d'utilisateur existe déjà !"})

# --- 4. رابط جلب كاع المؤسسات باش يبانوا فالجدول د الأدمين ---
@app.route('/get_etablissements', methods=['GET'])
def get_etablissements():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, etablissement_name, username FROM users WHERE role='direction'")
    rows = cursor.fetchall()
    conn.close()
    return jsonify([{"id": r[0], "etablissement_name": r[1], "username": r[2]} for r in rows])

# --- 5. رابط حذف مؤسسة ---
@app.route('/delete_etablissement/<int:user_id>', methods=['DELETE'])
def delete_etablissement(user_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

# --- 6. رابط حفظ الوجبات اليومية ---
@app.route('/save_repas', methods=['POST'])
def save_repas():
    data = request.json
    name = data.get('etablissement_name')
    date = data.get('date')
    pt_dej = data.get('petit_dejeuner')
    dej = data.get('dejeuner')
    din = data.get('diner')
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # واش ديجا سيزات اليوم؟
    cursor.execute("SELECT id FROM repas WHERE etablissement_name=? AND date_saisie=?", (name, date))
    if cursor.fetchone():
        conn.close()
        return jsonify({"status": "blocked"})
        
    cursor.execute("INSERT INTO repas (etablissement_name, date_saisie, petit_dejeuner, dejeuner, diner) VALUES (?, ?, ?, ?, ?)", (name, date, pt_dej, dej, din))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

# --- 7. رابط جلب كاع الوجبات للأدمين ---
@app.route('/get_repas', methods=['GET'])
def get_repas():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, etablissement_name, date_saisie, petit_dejeuner, dejeuner, diner FROM repas")
    rows = cursor.fetchall()
    conn.close()
    return jsonify([{"id": r[0], "etablissement": r[1], "date": r[2], "petit_dejeuner": r[3], "dejeuner": r[4], "diner": r[5]} for r in rows])

# --- 8. رابط إلغاء القفل (Débloquer) ---
@app.route('/unlock_repas/<int:repas_id>', methods=['DELETE'])
def unlock_repas(repas_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM repas WHERE id=?", (repas_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

# --- 9. رابط التحقق من حالة البلوكاج الحالية ---
@app.route('/check_status', methods=['POST'])
def check_status():
    data = request.json
    name = data.get('etablissement_name')
    date = data.get('date')
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM repas WHERE etablissement_name=? AND date_saisie=?", (name, date))
    exists = cursor.fetchone()
    conn.close()
    
    if exists: return jsonify({"status": "blocked"})
    return jsonify({"status": "open"})
# --- 10. رابط تغيير الرقم السري للمؤسسة الحالية ---
@app.route('/change_password', methods=['POST'])
def change_password():
    data = request.json
    name = data.get('etablissement_name')
    new_password = data.get('new_password')
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # تحديث الباسورد ف جدول المستخدمين بناءً على اسم المؤسسة
    cursor.execute("UPDATE users SET password=? WHERE etablissement_name=?", (new_password, name))
    conn.commit()
    conn.close()
    
    return jsonify({"status": "success", "message": "Mot de passe modifié avec succès !"})
# --- 11. رابط إعادة تعيين الرقم السري (Reset Pwd) للمؤسسة ---
@app.route('/reset_password', methods=['POST'])
def reset_password():
    data = request.json
    name = data.get('etablissement_name')
    
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # إعادة الباسورد للقيمة الافتراضية '1234' بناءً على اسم المؤسسة
    cursor.execute("UPDATE users SET password='1234' WHERE etablissement_name=?", (name,))
    conn.commit()
    conn.close()
    
    return jsonify({"status": "success", "message": "Le mot de passe a été réinitialisé à '1234' !"})

# --- 12. رابط تحديث معلومات الأدمين (Username + Password) ---
@app.route('/update_admin_profile', methods=['POST'])
def update_admin_profile():
    try:
        data = request.json
        new_username = data.get('new_username')
        new_password = data.get('new_password')
        
        # التأكد بلي الخانات ماشي خاويين
        if not new_username or not new_password:
            return jsonify({"status": "error", "message": "Champs vides !"}), 400
            
        # الاتصال بقاعدة البيانات (تأكدي من سمية الملف database.db واش هي لي عندك)
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # تحديث السطر لي الـ role ديالو 'admin'
        cursor.execute("""
            UPDATE users 
            SET username = ?, password = ? 
            WHERE role = 'admin'
        """, (new_username.strip(), new_password.strip()))
        
        conn.commit()
        conn.close()
        
        return jsonify({"status": "success", "message": "Profil Admin mis à jour avec succès !"})
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
if __name__ == '__main__':
    app.run(port=5000, debug=True)