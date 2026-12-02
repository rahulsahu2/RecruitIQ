"""Empty all recruitment records before live use. Logins, roles, options and settings are kept.

    python scripts/clear_test_data.py          shows what would be deleted
    python scripts/clear_test_data.py --yes    backs up, then deletes

Stop the application first. Uses DATABASE_URL from .env, like the application.
"""
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ['RECRUITIQ_DISABLE_SCHEDULER'] = '1'
from sqlalchemy import func, select

from app.main import Base, Document, engine, settings

KEEP = {'users', 'roles', 'permissions', 'role_permissions', 'common_options', 'company_profile', 'branches',
        'departments', 'teams', 'email_templates', 'message_templates', 'workflow_rules', 'telegram_recipients',
        'scheduled_exports', 'recruitment_colour_preferences', 'status_colour_preferences'}
tables = [t for t in reversed(Base.metadata.sorted_tables) if t.name not in KEEP]

with engine.connect() as connection:
    counts = {t.name: connection.execute(select(func.count()).select_from(t)).scalar() for t in tables}
    files = [Path(p) for (p,) in connection.execute(select(Document.__table__.c.storage_path)) if p]

print('Database:', engine.url.render_as_string(hide_password=True))
for name, count in sorted(counts.items()):
    if count:
        print(f'  {name}: {count}')
print(f'  stored document files: {sum(f.is_file() for f in files)}')
if '--yes' not in sys.argv:
    sys.exit('Nothing deleted. Run again with --yes to delete the records above.')

stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
backup = Path(settings.backup_root) / f'before-clear-{stamp}'
if engine.url.get_backend_name() == 'sqlite':
    backup.mkdir(parents=True)
    shutil.copy2(engine.url.database, backup / Path(engine.url.database).name)
elif '--backup-done' not in sys.argv:
    sys.exit('This is not SQLite. Take a database backup yourself, then add --backup-done.')

root = Path(settings.document_root).resolve()
owned = [f.resolve() for f in files if f.is_file() and root in f.resolve().parents]
for f in owned:
    target = backup / 'documents' / f.relative_to(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(f, target)

with engine.begin() as connection:
    for table in tables:
        connection.execute(table.delete())
for f in owned:
    f.unlink()
    Path(str(f) + '.txt').unlink(missing_ok=True)
print('Deleted. Backup saved in', backup)
