from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import SMSForm
from .models import SMSLog
from .services import send_sms


def send_view(request):
    if request.method == "POST":
        form = SMSForm(request.POST)
        if form.is_valid():
            recipient = form.cleaned_data["recipient"]
            body = form.cleaned_data["message"]
            result = send_sms(recipient, body)
            SMSLog.objects.create(
                recipient=recipient,
                message=body,
                status=SMSLog.Status.SUBMITTED if result.success else SMSLog.Status.FAILED,
                detail=result.message[:255],
            )
            (messages.success if result.success else messages.error)(request, result.message)
            return redirect("send")  # Post/Redirect/Get avoids duplicate sends on refresh
    else:
        form = SMSForm()
    return render(request, "sms_app/send.html", {"form": form})


def history_view(request):
    logs = SMSLog.objects.all()
    context = {
        "logs": logs[:50],
        "total": logs.count(),
        "submitted": logs.filter(status=SMSLog.Status.SUBMITTED).count(),
        "failed": logs.filter(status=SMSLog.Status.FAILED).count(),
    }
    return render(request, "sms_app/history.html", context)
