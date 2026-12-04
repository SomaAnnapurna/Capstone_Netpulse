from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .management.commands.seed_devices import SEED_DEVICES
from .models import Device


def make_device(device_id, name, device_type, status, ip, location):
    return Device.objects.create(
        device_id=device_id,
        device_name=name,
        device_type=device_type,
        status=status,
        ip_address=ip,
        location=location,
    )


class DeviceModelAdminTests(TestCase):
    def test_status_defaults_online_and_string_is_readable(self):
        device = Device(
            device_id="MODEL-01",
            device_name="Model Test Router",
            device_type=Device.DeviceType.ROUTER,
            ip_address="192.0.2.1",
            location="Chennai",
        )
        self.assertEqual(device.status, Device.Status.ONLINE)
        device.save()
        self.assertEqual(str(device), "MODEL-01 — Model Test Router")

    def test_device_id_is_unique(self):
        make_device("UNIQUE-01", "Unique Router", "router", "online", "192.0.2.2", "Chennai")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_device("UNIQUE-01", "Duplicate ID", "router", "online", "192.0.2.3", "Mumbai")

    def test_device_is_registered_with_admin_search_filters_and_columns(self):
        self.assertIn(Device, admin.site._registry)
        device_admin = admin.site._registry[Device]
        self.assertIn("device_id", device_admin.list_display)
        self.assertIn("location", device_admin.list_display)
        self.assertIn("device_name", device_admin.search_fields)
        self.assertIn("device_type", device_admin.list_filter)
        self.assertEqual(device_admin.ordering, ("device_id",))

    def test_authenticated_admin_can_open_device_creation_form(self):
        user = get_user_model().objects.create_superuser(
            username="temporary-test-admin",
            email="test@example.invalid",
            password="temporary-test-password",
        )
        self.client.force_login(user)
        response = self.client.get(reverse("admin:devices_device_add"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Device id")
        self.assertContains(response, "Location")


class DashboardInventoryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        make_device("RTR-01", "Chennai Core Router", "router", "online", "10.1.0.1", "Chennai")
        make_device("SW-01", "Mumbai Access Switch", "switch", "offline", "10.1.0.2", "Mumbai")
        make_device("SRV-01", "Bengaluru App Server", "server", "online", "10.1.0.3", "Bengaluru")

    def test_dashboard_counts_are_derived_from_database(self):
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_devices"], 3)
        self.assertEqual(response.context["online_count"], 2)
        self.assertEqual(response.context["offline_count"], 1)
        self.assertEqual(response.context["location_count"], 3)
        self.assertContains(response, reverse("admin:devices_device_add"))

    def test_inventory_lists_devices_and_includes_created_date(self):
        response = self.client.get(reverse("devices:device_list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["devices"]), 3)
        self.assertContains(response, "Chennai Core Router")
        self.assertContains(response, "Added")

    def test_search_matches_device_id_name_ip_and_location(self):
        for term in ("RTR-01", "Core Router", "10.1.0.1", "Chennai"):
            with self.subTest(term=term):
                response = self.client.get(reverse("devices:device_list"), {"search": term})
                self.assertEqual(response.status_code, 200)
                self.assertEqual([d.device_id for d in response.context["devices"]], ["RTR-01"])

    def test_status_type_filters_combine_and_clear(self):
        combined = self.client.get(
            reverse("devices:device_list"),
            {"status": "online", "device_type": "router"},
        )
        self.assertEqual([d.device_id for d in combined.context["devices"]], ["RTR-01"])
        self.assertContains(combined, 'value="online" selected')
        self.assertContains(combined, 'value="router" selected')
        offline = self.client.get(reverse("devices:device_list"), {"status": "offline"})
        self.assertEqual([d.device_id for d in offline.context["devices"]], ["SW-01"])
        servers = self.client.get(reverse("devices:device_list"), {"device_type": "server"})
        self.assertEqual(servers.context["devices"].count(), 1)
        cleared = self.client.get(reverse("devices:device_list"))
        self.assertEqual(cleared.context["devices"].count(), 3)

    def test_invalid_filters_are_ignored(self):
        response = self.client.get(
            reverse("devices:device_list"),
            {"status": "unknown", "device_type": "other"},
        )
        self.assertEqual(response.context["devices"].count(), 3)
        self.assertEqual(response.context["status_filter"], "")
        self.assertEqual(response.context["type_filter"], "")


class EmptyInventoryTests(TestCase):
    def test_dashboard_and_inventory_have_empty_states(self):
        dashboard = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(dashboard.context["total_devices"], 0)
        self.assertEqual(dashboard.context["online_count"], 0)
        self.assertEqual(dashboard.context["offline_count"], 0)
        self.assertEqual(dashboard.context["location_count"], 0)
        inventory = self.client.get(reverse("devices:device_list"))
        self.assertContains(inventory, "No devices registered yet")


class SeedDevicesTests(TestCase):
    def test_seed_creates_expected_counts_and_is_repeatable(self):
        first = StringIO()
        second = StringIO()
        call_command("seed_devices", stdout=first)
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(Device.objects.filter(status="online").count(), 11)
        self.assertEqual(Device.objects.filter(status="offline").count(), 4)
        self.assertEqual(Device.objects.values("location").distinct().count(), 5)
        call_command("seed_devices", stdout=second)
        self.assertEqual(Device.objects.count(), 15)
        self.assertIn("created=15, existing=0, current_total=15", first.getvalue())
        self.assertIn("created=0, existing=15, current_total=15", second.getvalue())

    def test_seed_does_not_overwrite_existing_learner_device(self):
        make_device(
            "NPL-RTR-005",
            "Learner Custom Router",
            "router",
            "online",
            "192.168.55.5",
            "Learner Location",
        )
        output = StringIO()
        call_command("seed_devices", stdout=output)
        learner_device = Device.objects.get(device_id="NPL-RTR-005")
        self.assertEqual(learner_device.device_name, "Learner Custom Router")
        self.assertEqual(learner_device.ip_address, "192.168.55.5")
        self.assertEqual(learner_device.location, "Learner Location")
        self.assertIn("created=14, existing=1, current_total=15", output.getvalue())

    def test_seed_definition_distribution(self):
        self.assertEqual(len(SEED_DEVICES), 15)
        self.assertEqual(len({row[0] for row in SEED_DEVICES}), 15)
        for value in ("router", "switch", "server"):
            self.assertEqual(sum(row[2] == value for row in SEED_DEVICES), 5)
        self.assertEqual(sum(row[4] == "online" for row in SEED_DEVICES), 11)
        self.assertEqual(sum(row[4] == "offline" for row in SEED_DEVICES), 4)
        self.assertEqual(len({row[5] for row in SEED_DEVICES}), 5)
