from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.http import require_GET
from urllib.parse import urlencode


@require_GET
def blood_request(request):
    url = reverse("hospital_portal")
    group = request.GET.get("blood_group")
    if group:
        url += "?" + urlencode({"blood_group": group})
    return redirect(url)


@require_GET
def request_success(request):
    return redirect("hospital_portal")
