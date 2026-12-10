import os
from flask import Flask, render_template
import pymysql
from dotenv import load_dotenv
load_dotenv()
host=os.getenv("DB_HOST")
user=os.getenv("DB_USER")
password=os.getenv("DB_PASSWORD")
database=os.getenv("DB_NAME")
app=Flask(__name__)
app.secret_key=os.getenv("SECRET_KEY")
def get_db():
    return pymysql.connect(host=host,user=user,password=password,database=database)
@app.route("/")
def home():
    return "File Manager running"
@app.route("/register")
def reigster():
    return render_template("register.html")
if __name__=="__main__":
    app.run(debug=True)

