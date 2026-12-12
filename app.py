from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = "supersecretkey"

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def get_db():
    return sqlite3.connect("chatbot.db")

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS chats (id INTEGER PRIMARY KEY, user_id INTEGER, message TEXT, reply TEXT)")
    conn.commit()
    conn.close()

init_db()

@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username,password))
        user = c.fetchone()
        conn.close()
        if user:
            session["user_id"] = user[0]
            session["username"] = user[1]
            return redirect("/chatpage")
    return render_template("login.html")

@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username,password) VALUES (?,?)",(username,password))
            conn.commit()
        except:
            pass
        conn.close()
        return redirect("/")
    return render_template("signup.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect("/")
    return render_template("profile.html", username=session["username"])

@app.route("/chatpage")
def chatpage():
    if "user_id" not in session:
        return redirect("/")
    return render_template("chat.html", username=session["username"])

@app.route("/history")
def history():
    if "user_id" not in session:
        return redirect("/")
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT message, reply FROM chats WHERE user_id=?", (session["user_id"],))
    chats = c.fetchall()
    conn.close()
    return render_template("history.html", chats=chats)

@app.route("/chat", methods=["POST"])
def chat():
    user_message = request.json["message"]
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": user_message}]
    )
    reply = response.choices[0].message.content

    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO chats (user_id,message,reply) VALUES (?,?,?)",
              (session["user_id"], user_message, reply))
    conn.commit()
    conn.close()

    return jsonify({"reply": reply})

if __name__ == "__main__":
    app.run(debug=True)
