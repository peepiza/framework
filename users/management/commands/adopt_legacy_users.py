from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.recorder import MigrationRecorder


class Command(BaseCommand):
    help = "Регистрирует существующие таблицы пользователей перед переходом на users.User"

    def handle(self, *args, **options):
        initial = ("users", "0001_initial")
        with transaction.atomic():
            recorder = MigrationRecorder(connection)
            applied = recorder.applied_migrations()
            if initial in applied:
                self.stdout.write("Таблицы пользователей уже зарегистрированы")
                return

            if ("auth", "0012_alter_user_first_name_max_length") not in applied:
                raise CommandError("Для новой БД выполните migrate")

            loader = MigrationLoader(connection)
            user = loader.project_state(initial).apps.get_model("users", "User")
            models = [user, user.groups.through, user.user_permissions.through]
            with connection.cursor() as cursor:
                tables = connection.introspection.table_names(cursor)
                for model in models:
                    table = model._meta.db_table
                    if table not in tables:
                        raise CommandError(f"Таблица {table} отсутствует")
                    columns = connection.introspection.get_table_description(cursor, table)
                    if {column.name for column in columns} != {
                        field.column for field in model._meta.local_fields
                    }:
                        raise CommandError(f"Схема таблицы {table} отличается от ожидаемой")

            recorder.record_applied(*initial)
        self.stdout.write(self.style.SUCCESS("Таблицы зарегистрированы. Выполните migrate"))
