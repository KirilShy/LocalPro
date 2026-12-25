from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from providers.models import Availability, ProviderProfile, Service
from users.models import User

PASSWORD = 'demo-pass-123'

PROVIDERS = [
    ('anna', 'Anna Nowak Coaching', 'Coaching', 'Warsaw', 'Career coaching for people changing jobs.', [
        ('Career consultation', 60, 180), ('CV review', 30, 90),
    ]),
    ('marek', 'Marek Bike Service', 'Repairs', 'Siedlce', 'City and road bikes, usually ready the same day.', [
        ('Full service', 90, 160), ('Brake adjustment', 30, 50),
    ]),
    ('ola', 'Ola Teaches Maths', 'Tutoring', 'Online', 'Secondary school maths, calmly and from the basics.', [
        ('Lesson', 60, 100),
    ]),
]


class Command(BaseCommand):
    help = 'Creates demo providers, services and open slots for local development.'

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('seed_demo creates accounts with a public password, so it only runs with DEBUG=True.')
        if User.objects.filter(username='anna').exists():
            self.stdout.write('Demo data is already there.')
            return

        tomorrow = timezone.localtime().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)
        for username, name, category, location, bio, services in PROVIDERS:
            user = User.objects.create_user(username, password=PASSWORD, role=User.Role.PROVIDER)
            profile = ProviderProfile.objects.create(
                user=user, business_name=name, category=category, location=location, bio=bio
            )
            for index, (title, minutes, price) in enumerate(services):
                service = Service.objects.create(
                    provider=profile, title=title, duration_minutes=minutes, price=price
                )
                for day in range(3):
                    for hour in (0, 4):
                        start = tomorrow + timedelta(days=day, hours=hour + index * 2)
                        Availability.objects.create(
                            provider=profile, service=service,
                            start_time=start, end_time=start + timedelta(minutes=minutes),
                        )
        User.objects.create_user('client', password=PASSWORD, role=User.Role.CLIENT)
        self.stdout.write(self.style.SUCCESS(f'Done. Log in as "client" or "anna" with the password {PASSWORD}'))
