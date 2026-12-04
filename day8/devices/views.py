from django.db.models import Q
from django.shortcuts import render
from django.urls import reverse

from .models import Device


def dashboard(request):
    devices = Device.objects.all()
    context = {
        "total_devices": devices.count(),
        "online_count": devices.filter(status=Device.Status.ONLINE).count(),
        "offline_count": devices.filter(status=Device.Status.OFFLINE).count(),
        "location_count": devices.values("location").distinct().count(),
        "admin_add_url": reverse("admin:devices_device_add"),
    }
    return render(request, "devices/dashboard.html", context)


def device_list(request):
    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")
    device_type = request.GET.get("device_type", "")

    devices = Device.objects.all()
    if search:
        devices = devices.filter(
            Q(device_id__icontains=search)
            | Q(device_name__icontains=search)
            | Q(ip_address__icontains=search)
            | Q(location__icontains=search)
        )
    valid_statuses = {value for value, _ in Device.Status.choices}
    valid_types = {value for value, _ in Device.DeviceType.choices}
    if status in valid_statuses:
        devices = devices.filter(status=status)
    else:
        status = ""
    if device_type in valid_types:
        devices = devices.filter(device_type=device_type)
    else:
        device_type = ""

    context = {
        "devices": devices,
        "search": search,
        "status_filter": status,
        "type_filter": device_type,
        "statuses": Device.Status.choices,
        "device_types": Device.DeviceType.choices,
        "admin_add_url": reverse("admin:devices_device_add"),
    }
    return render(request, "devices/device_list.html", context)
