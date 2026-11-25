"""Reset the local RecruitIQ administrator password to the initial password.
Usage: python reset_admin.py
This only targets the local SQLite database configured by .env (or the default data/recruitiq.db).
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.main import SessionLocal, User, hash_password

def main():
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.username == 'admin').first()
        if not admin:
            admin = User(username='admin', role='admin', full_name='System Administrator', active=True)
            db.add(admin)
        admin.password_hash = hash_password('admin')
        admin.role = 'admin'
        admin.active = True
        admin.must_change_password = False
        db.commit()
        from app.main import settings
        print('\nRecruitIQ administrator has been reset successfully.')
        print('Database  :', settings.database_url)
        print('Username : admin')
        print('Password : admin')
        print('You will be required to change the password after login.\n')
    finally:
        db.close()

if __name__ == '__main__':
    main()
