from alembic import context

from app.db import database_url, get_engine
from app.models import Base


def migrate(**options):
    context.configure(target_metadata=Base.metadata, **options)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    migrate(url=database_url(), literal_binds=True)
elif "connection" in context.config.attributes:
    migrate(connection=context.config.attributes["connection"])
else:
    with get_engine().connect() as connection:
        migrate(connection=connection)
