from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Создаёт группу редакторов помещений'

    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name='Редакторы помещений')
        group.permissions.add(
            *
            Permission.objects.filter(
                content_type__app_label='rooms',
                codename__in=[
                    'view_room',
                    'change_room',
                    'change_room_image']))
        self.stdout.write(self.style.SUCCESS('Группа настроена'))
