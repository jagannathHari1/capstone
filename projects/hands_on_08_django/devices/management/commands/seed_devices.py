from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


DEVICES = (
    ("RTR-001", "Chennai Edge Router", Device.DeviceType.ROUTER, "10.20.1.1", Device.Status.ONLINE, "Chennai"),
    ("RTR-002", "Bengaluru Core Router", Device.DeviceType.ROUTER, "10.20.2.1", Device.Status.ONLINE, "Bengaluru"),
    ("RTR-003", "Hyderabad Branch Router", Device.DeviceType.ROUTER, "10.20.3.1", Device.Status.ONLINE, "Hyderabad"),
    ("RTR-004", "Coimbatore WAN Router", Device.DeviceType.ROUTER, "10.20.4.1", Device.Status.ONLINE, "Coimbatore"),
    ("RTR-005", "Mumbai Backup Router", Device.DeviceType.ROUTER, "10.20.5.1", Device.Status.OFFLINE, "Mumbai"),
    ("SWT-001", "Chennai Distribution Switch", Device.DeviceType.SWITCH, "10.20.1.11", Device.Status.ONLINE, "Chennai"),
    ("SWT-002", "Bengaluru Access Switch", Device.DeviceType.SWITCH, "10.20.2.11", Device.Status.ONLINE, "Bengaluru"),
    ("SWT-003", "Hyderabad Core Switch", Device.DeviceType.SWITCH, "10.20.3.11", Device.Status.ONLINE, "Hyderabad"),
    ("SWT-004", "Coimbatore Lab Switch", Device.DeviceType.SWITCH, "10.20.4.11", Device.Status.ONLINE, "Coimbatore"),
    ("SWT-005", "Mumbai Floor Switch", Device.DeviceType.SWITCH, "10.20.5.11", Device.Status.OFFLINE, "Mumbai"),
    ("SRV-001", "Chennai Application Server", Device.DeviceType.SERVER, "10.20.1.21", Device.Status.ONLINE, "Chennai"),
    ("SRV-002", "Bengaluru Database Server", Device.DeviceType.SERVER, "10.20.2.21", Device.Status.ONLINE, "Bengaluru"),
    ("SRV-003", "Hyderabad File Server", Device.DeviceType.SERVER, "10.20.3.21", Device.Status.ONLINE, "Hyderabad"),
    ("SRV-004", "Coimbatore Backup Server", Device.DeviceType.SERVER, "10.20.4.21", Device.Status.OFFLINE, "Coimbatore"),
    ("SRV-005", "Mumbai Monitoring Server", Device.DeviceType.SERVER, "10.20.5.21", Device.Status.OFFLINE, "Mumbai"),
)


class Command(BaseCommand):
    help = "Create the repeatable 15-device NetPulse sample inventory."

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0

        with transaction.atomic():
            for device_id, name, device_type, ip, status, location in DEVICES:
                _, created = Device.objects.get_or_create(
                    device_id=device_id,
                    defaults={
                        "device_name": name,
                        "device_type": device_type,
                        "ip_address": ip,
                        "status": status,
                        "location": location,
                    },
                )
                if created:
                    created_count += 1
                else:
                    existing_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: created={created_count}, "
                f"existing={existing_count}, current_total={Device.objects.count()}"
            )
        )
