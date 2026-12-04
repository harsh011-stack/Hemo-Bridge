import csv

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Sum, Q
from django.http import HttpResponse, Http404
from django.utils import timezone
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache

from bloodbank.models import BloodInventory
from donors.models import Donor
from requests.models import BloodRequest


@never_cache
@staff_member_required(login_url="staff_login")
@require_GET
def download_report(request, report_type):
    if report_type not in ("inventory", "donors", "requests"):
        raise Http404("Unknown report")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="hemobridge-{report_type}-{timezone.localdate()}.csv"'
    )
    response.write("\ufeff")
    writer = csv.writer(response)

    if report_type == "inventory":
        writer.writerow(["Blood group", "Available units", "Stock status"])
        stock = dict(BloodInventory.objects.values_list("blood_group", "units_available"))
        for group, _ in BloodInventory.BLOOD_GROUP_CHOICES:
            units = stock.get(group)
            status = ("Missing record" if units is None else
                      "Out of stock" if units == 0 else
                      "Critical" if units < 5 else
                      "Low stock" if units < 10 else "Available")
            writer.writerow([group, units if units is not None else "", status])
    elif report_type == "donors":
        writer.writerow(["Blood group", "Registered donors", "Marked available", "Marked unavailable"])
        counts = {row["blood_group"]: row for row in Donor.objects.values("blood_group").annotate(
            total=Count("id"), available=Count("id", filter=Q(is_available=True)))}
        for group, _ in Donor.BLOOD_GROUP_CHOICES:
            row = counts.get(group, {})
            total, available = row.get("total", 0), row.get("available", 0)
            writer.writerow([group, total, available, total - available])
    else:
        writer.writerow(["Blood group", "Request status", "Request count", "Units requested"])
        counts = {(row["blood_group"], row["status"]): row for row in
                  BloodRequest.objects.values("blood_group", "status").annotate(
                      total=Count("id"), units=Sum("units_required"))}
        for group, _ in BloodRequest.BLOOD_GROUP_CHOICES:
            for status, _ in BloodRequest.STATUS_CHOICES:
                row = counts.get((group, status), {})
                writer.writerow([group, status, row.get("total", 0), row.get("units", 0)])
    return response
