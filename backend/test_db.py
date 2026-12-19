import os
import pymysql

from dotenv import load_dotenv

load_dotenv()

try:

    connection = pymysql.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )

    print("Database Connected Successfully!")

    with connection.cursor() as cursor:

        cursor.execute("SELECT DATABASE(), VERSION()")

        result = cursor.fetchone()

        print("Database:", result[0])
        print("MySQL Version:", result[1])

    connection.close()

except Exception as e:

    print("Database Connection Failed!")
    print("Error:", e)