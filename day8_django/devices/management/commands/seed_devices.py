from django.core.management.base import BaseCommand

from devices.models import Device


SEED_DEVICES = (
    ("NPL-RTR-001", "Chennai Core Router", "router", "10.80.1.1", "online", "Chennai"),
    ("NPL-RTR-002", "Bengaluru Branch Router", "router", "10.80.1.2", "online", "Bengaluru"),
    ("NPL-RTR-003", "Hyderabad Edge Router", "router", "10.80.1.3", "online", "Hyderabad"),
    ("NPL-RTR-004", "Coimbatore Gateway Router", "router", "10.80.1.4", "online", "Coimbatore"),
    ("NPL-RTR-005", "Mumbai Branch Router", "router", "10.80.1.5", "offline", "Mumbai"),
    ("NPL-SW-001", "Chennai Access Switch", "switch", "10.80.2.11", "online", "Chennai"),
    ("NPL-SW-002", "Bengaluru Floor Switch", "switch", "10.80.2.12", "online", "Bengaluru"),
    ("NPL-SW-003", "Hyderabad Core Switch", "switch", "10.80.2.13", "online", "Hyderabad"),
    ("NPL-SW-004", "Coimbatore Lab Switch", "switch", "10.80.2.14", "online", "Coimbatore"),
    ("NPL-SW-005", "Mumbai Access Switch", "switch", "10.80.2.15", "offline", "Mumbai"),
    ("NPL-SRV-001", "Chennai App Server", "server", "172.20.80.21", "online", "Chennai"),
    ("NPL-SRV-002", "Bengaluru Database Server", "server", "172.20.80.22", "online", "Bengaluru"),
    ("NPL-SRV-003", "Hyderabad Backup Server", "server", "172.20.80.23", "online", "Hyderabad"),
    ("NPL-SRV-004", "Coimbatore File Server", "server", "172.20.80.24", "offline", "Coimbatore"),
    ("NPL-SRV-005", "Mumbai Monitoring Server", "server", "172.20.80.25", "offline", "Mumbai"),
)

TYPE_CHOICES = {
    "router": Device.DeviceType.ROUTER,
    "switch": Device.DeviceType.SWITCH,
    "server": Device.DeviceType.SERVER,
}
STATUS_CHOICES = {
    "online": Device.Status.ONLINE,
    "offline": Device.Status.OFFLINE,
}


class Command(BaseCommand):
    help = "Insert the 15 repeatable NetPulse Django practice devices."

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0
        for device_id, name, device_type, ip, status, location in SEED_DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    "device_name": name,
                    "device_type": TYPE_CHOICES[device_type],
                    "ip_address": ip,
                    "status": STATUS_CHOICES[status],
                    "location": location,
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                "Seed complete: created={}, existing={}, current_total={}".format(
                    created_count, existing_count, Device.objects.count()
                )
            )
        )
