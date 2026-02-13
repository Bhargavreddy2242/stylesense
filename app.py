from flask import Flask, render_template, request, redirect, session
import cv2, os, sqlite3, numpy as np

app = Flask(__name__)
app.secret_key = "styleai_secret"

UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ---------------- DATABASE ----------------

def db():
    return sqlite3.connect("database.db")

def init_db():
    con = db()
    cur = con.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, email TEXT, password TEXT, role TEXT)""")
    con.commit()
    con.close()

init_db()

# ---------------- AI LOGIC ----------------

def detect_face_and_skin(image_path):
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    faces = face_cascade.detectMultiScale(gray, 1.2, 5)

    if len(faces) == 0:
        return "No Face", None, None

    x,y,w,h = faces[0]
    face = img[y:y+h, x:x+w]
    face = cv2.cvtColor(face, cv2.COLOR_BGR2RGB)

    avg = face.mean(axis=0).mean(axis=0)
    r,g,b = avg

    if r > 200 and g > 180:
        tone = "Fair"
    elif r > 160:
        tone = "Medium"
    elif r > 120:
        tone = "Olive"
    else:
        tone = "Deep"

    shape = detect_body_shape(img)

    return tone, recommend_colors(tone), shape

def detect_body_shape(img):
    h,w,_ = img.shape
    ratio = h/w

    if ratio > 1.9:
        return "Slim Body"
    elif ratio > 1.6:
        return "Athletic Body"
    else:
        return "Broad Body"

def recommend_colors(tone):

    colors = {
        "Fair":{
            "shirts":["Sky Blue","Lavender","Mint Green","Pastel Pink"],
            "pants":["Navy Blue","Charcoal Grey","Beige"]
        },
        "Medium":{
            "shirts":["Royal Blue","Maroon","Teal","Olive Green"],
            "pants":["Black","Khaki","Dark Blue"]
        },
        "Olive":{
            "shirts":["Mustard","Rust","Emerald Green","White"],
            "pants":["Brown","Dark Grey","Denim Blue"]
        },
        "Deep":{
            "shirts":["White","Bright Yellow","Cobalt Blue","Crimson"],
            "pants":["Light Grey","Beige","Denim Blue"]
        }
    }

    return colors[tone]

# ---------------- ROUTES ----------------

@app.route('/')
def home():
    return render_template("index.html")

@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        e=request.form['email']
        p=request.form['password']

        con=db();cur=con.cursor()
        cur.execute("SELECT * FROM users WHERE email=? AND password=?",(e,p))
        user=cur.fetchone();con.close()

        if user:
            session['user']=user[1]
            session['role']=user[4]
            return redirect('/admin' if user[4]=='admin' else '/dashboard')

    return render_template("login.html")

@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        n=request.form['name']
        e=request.form['email']
        p=request.form['password']

        con=db();cur=con.cursor()
        cur.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,'user')",(n,e,p))
        con.commit();con.close()

        return redirect('/login')

    return render_template("register.html")

@app.route('/dashboard')
def dashboard():
    return render_template("dashboard.html")

@app.route('/analyzer',methods=['GET','POST'])
def analyzer():
    tone=None; colors=None; shape=None

    if request.method=='POST':
        file=request.files['image']
        path=os.path.join(UPLOAD_FOLDER,file.filename)
        file.save(path)

        tone,colors,shape = detect_face_and_skin(path)

    return render_template("analyzer.html",tone=tone,colors=colors,shape=shape)

@app.route('/admin')
def admin():
    con=db();cur=con.cursor()
    cur.execute("SELECT name,email,role FROM users")
    users=cur.fetchall();con.close()
    return render_template("admin.html",users=users)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__=="__main__":
    app.run(debug=True)
