import secrets
from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .management.commands.seed_devices import DEVICES
from .models import Device


def device_values(**overrides):
    values = {
        "device_id": "RTR-TEST-01",
        "device_name": "Test Edge Router",
        "device_type": Device.DeviceType.ROUTER,
        "ip_address": "10.30.0.1",
        "location": "Chennai",
    }
    values.update(overrides)
    return values


class DeviceModelAndAdminTests(TestCase):
    def test_default_status_is_online(self):
        device = Device.objects.create(**device_values())

        self.assertEqual(device.status, Device.Status.ONLINE)

    def test_device_id_must_be_unique(self):
        Device.objects.create(**device_values())

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Device.objects.create(
                    **device_values(device_name="Duplicate Router")
                )

    def test_string_representation_contains_id_and_name(self):
        device = Device.objects.create(**device_values())

        self.assertEqual(str(device), "RTR-TEST-01 - Test Edge Router")

    def test_device_is_registered_with_required_admin_columns(self):
        self.assertTrue(admin.site.is_registered(Device))

        model_admin = admin.site._registry[Device]
        self.assertEqual(
            model_admin.list_display,
            (
                "device_id",
                "device_name",
                "device_type",
                "ip_address",
                "status",
                "location",
            ),
        )
        self.assertEqual(
            model_admin.search_fields,
            ("device_id", "device_name", "ip_address"),
        )
        self.assertEqual(model_admin.list_filter, ("device_type", "status"))
        self.assertEqual(model_admin.ordering, ("device_id",))

    def test_authenticated_admin_can_open_device_list_and_add_form(self):
        user = get_user_model().objects.create_superuser(
            username="admin-test",
            email="admin-test@example.invalid",
            password=secrets.token_urlsafe(48),
        )
        changelist_url = reverse("admin:devices_device_changelist")
        add_url = reverse("admin:devices_device_add")

        self.assertEqual(self.client.get(add_url).status_code, 302)
        self.client.force_login(user)

        self.assertEqual(self.client.get(changelist_url).status_code, 200)
        add_response = self.client.get(add_url)
        self.assertEqual(add_response.status_code, 200)
        self.assertContains(add_response, "Device id:")


class DashboardAndInventoryTests(TestCase):
    def test_empty_dashboard_displays_zero_counts(self):
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Device overview")
        for value in ("total_devices", "online_devices", "offline_devices"):
            self.assertEqual(response.context[value], 0)
        self.assertEqual(response.context["location_count"], 0)

    def test_dashboard_counts_are_database_derived(self):
        Device.objects.create(**device_values())
        Device.objects.create(
            **device_values(
                device_id="SRV-TEST-01",
                device_name="Test Database Server",
                device_type=Device.DeviceType.SERVER,
                ip_address="10.30.0.2",
                status=Device.Status.OFFLINE,
                location="Bengaluru",
            )
        )
        Device.objects.create(
            **device_values(
                device_id="RTR-TEST-02",
                device_name="Second Chennai Router",
                ip_address="10.30.0.3",
            )
        )

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.context["total_devices"], 3)
        self.assertEqual(response.context["online_devices"], 2)
        self.assertEqual(response.context["offline_devices"], 1)
        self.assertEqual(response.context["location_count"], 2)

    def test_inventory_lists_required_fields_and_admin_add_link(self):
        device = Device.objects.create(**device_values())

        response = self.client.get(reverse("device_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, device.device_id)
        self.assertContains(response, device.device_name)
        self.assertContains(response, device.ip_address)
        self.assertContains(response, device.location)
        self.assertContains(
            response,
            reverse("admin:devices_device_add"),
        )

    def test_search_matches_name_id_ip_and_location(self):
        values = (
            device_values(),
            device_values(
                device_id="SWT-TEST-02",
                device_name="Bengaluru Floor Switch",
                device_type=Device.DeviceType.SWITCH,
                ip_address="10.30.0.2",
                location="Bengaluru",
            ),
            device_values(
                device_id="SRV-TEST-03",
                device_name="Hyderabad Application Server",
                device_type=Device.DeviceType.SERVER,
                ip_address="10.30.0.3",
                location="Hyderabad",
            ),
            device_values(
                device_id="RTR-TEST-04",
                device_name="Coimbatore WAN Router",
                ip_address="10.30.0.4",
                location="Coimbatore",
            ),
        )
        for item in values:
            Device.objects.create(**item)

        for query, expected_id in (
            ("Floor Switch", "SWT-TEST-02"),
            ("TEST-03", "SRV-TEST-03"),
            ("10.30.0.4", "RTR-TEST-04"),
            ("Coimbatore", "RTR-TEST-04"),
        ):
            with self.subTest(query=query):
                response = self.client.get(
                    reverse("device_list"),
                    {"search": query},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [device.device_id for device in response.context["devices"]],
                    [expected_id],
                )

    def test_type_and_status_filters_can_be_combined_and_cleared(self):
        Device.objects.create(**device_values())
        Device.objects.create(
            **device_values(
                device_id="SRV-TEST-02",
                device_name="Offline Database Server",
                device_type=Device.DeviceType.SERVER,
                ip_address="10.30.0.2",
                status=Device.Status.OFFLINE,
            )
        )
        Device.objects.create(
            **device_values(
                device_id="SRV-TEST-03",
                device_name="Online File Server",
                device_type=Device.DeviceType.SERVER,
                ip_address="10.30.0.3",
            )
        )

        response = self.client.get(
            reverse("device_list"),
            {"device_type": "Server", "status": "Offline"},
        )
        self.assertEqual(
            [device.device_id for device in response.context["devices"]],
            ["SRV-TEST-02"],
        )
        self.assertContains(response, 'value="Server" selected')
        self.assertContains(response, 'value="Offline" selected')
        self.assertContains(response, reverse("device_list"))

    def test_no_matches_show_empty_state_and_clear_controls(self):
        response = self.client.get(
            reverse("device_list"),
            {"search": "no-device-with-this-name"},
        )

        self.assertContains(response, "No matching devices")
        self.assertContains(response, "Clear filters")

    def test_search_text_is_escaped_in_the_filter_form(self):
        query = "<script>alert(1)</script>"

        response = self.client.get(reverse("device_list"), {"search": query})

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, query)
        self.assertContains(response, "&lt;script&gt;")


class SeedDevicesCommandTests(TestCase):
    def test_seed_is_idempotent_and_preserves_existing_learner_record(self):
        learner_device = Device.objects.create(
            **device_values(
                device_id="LEARNER-KEEP",
                device_name="Learner's custom device",
                ip_address="10.30.9.9",
                location="Learner Lab",
            )
        )
        first_output = StringIO()
        second_output = StringIO()

        from django.core.management import call_command

        call_command("seed_devices", stdout=first_output)
        call_command("seed_devices", stdout=second_output)

        self.assertIn("created=15, existing=0, current_total=16", first_output.getvalue())
        self.assertIn("created=0, existing=15, current_total=16", second_output.getvalue())
        learner_device.refresh_from_db()
        self.assertEqual(learner_device.device_name, "Learner's custom device")
        self.assertEqual(learner_device.ip_address, "10.30.9.9")
        self.assertEqual(learner_device.location, "Learner Lab")

    def test_seeded_devices_have_required_distribution(self):
        from django.core.management import call_command

        call_command("seed_devices", stdout=StringIO())
        seed_ids = [record[0] for record in DEVICES]
        seeded_devices = Device.objects.filter(device_id__in=seed_ids)

        self.assertEqual(seeded_devices.count(), 15)
        self.assertEqual(
            seeded_devices.filter(status=Device.Status.ONLINE).count(),
            11,
        )
        self.assertEqual(
            seeded_devices.filter(status=Device.Status.OFFLINE).count(),
            4,
        )
        self.assertEqual(seeded_devices.values("location").distinct().count(), 5)
        for device_type in Device.DeviceType.values:
            with self.subTest(device_type=device_type):
                self.assertEqual(
                    seeded_devices.filter(device_type=device_type).count(),
                    5,
                )
