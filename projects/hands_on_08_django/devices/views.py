from django.db.models import Q
from django.shortcuts import render

from .models import Device


def dashboard(request):
    devices = Device.objects.all()
    context = {
        "total_devices": devices.count(),
        "online_devices": devices.filter(status=Device.Status.ONLINE).count(),
        "offline_devices": devices.filter(status=Device.Status.OFFLINE).count(),
        "location_count": devices.order_by().values("location").distinct().count(),
    }
    return render(request, "devices/dashboard.html", context)


def device_list(request):
    search = request.GET.get("search", "").strip()
    device_type = request.GET.get("device_type", "").strip()
    status = request.GET.get("status", "").strip()

    devices = Device.objects.all()
    if search:
        devices = devices.filter(
            Q(device_name__icontains=search)
            | Q(device_id__icontains=search)
            | Q(ip_address__icontains=search)
            | Q(location__icontains=search)
        )
    if device_type in Device.DeviceType.values:
        devices = devices.filter(device_type=device_type)
    if status in Device.Status.values:
        devices = devices.filter(status=status)

    context = {
        "devices": devices.order_by("device_id"),
        "search": search,
        "selected_device_type": device_type,
        "selected_status": status,
        "device_types": Device.DeviceType.choices,
        "statuses": Device.Status.choices,
        "has_filters": bool(search or device_type or status),
    }
    return render(request, "devices/device_list.html", context)

# Create your views here.
