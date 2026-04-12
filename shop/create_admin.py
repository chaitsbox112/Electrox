from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = 'Create admin user for shopkeeper'
    
    def handle(self, *args, **options):
        self.stdout.write('=== Create Shop Admin User ===')
        username = input('Enter username: ')
        email = input('Enter email: ')
        password = input('Enter password: ')
        
        # Check if user exists
        user_exists = User.objects.filter(username=username).exists()
        
        if user_exists:
            self.stdout.write(self.style.ERROR('Username already exists!'))
            return
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        user.is_staff = True  # Give staff access
        user.save()
        
        self.stdout.write(self.style.SUCCESS(f'Admin user "{username}" created successfully!'))
        self.stdout.write(f'Login URL: http://127.0.0.1:8000/admin-panel/')
        self.stdout.write(f'Username: {username}')