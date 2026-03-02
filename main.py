from database import SOCDatabase
from gui import SOCApp

if __name__ == "__main__":
    try:
        db = SOCDatabase()
        app = SOCApp(db)
        app.mainloop()
    except Exception as e:
        print("Error:", e)
        input("Press Enter to exit...")
