import os
import pymysql
from dotenv import load_dotenv
load_dotenv()
host=os.getenv("DB_HOST")
user=os.getenv("DB_USER")
password=os.getenv("DB_PASSWORD")
database=os.getenv("DB_NAME")
conn=pymysql.connect(host=host,user=user, password=password,database=database)
cursor=conn.cursor()
cursor.execute("SELECT 1")
records=cursor.fetchall()
print(records)
cursor.close()
conn.close()

