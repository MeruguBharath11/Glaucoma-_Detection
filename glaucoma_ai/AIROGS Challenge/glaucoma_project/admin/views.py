from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from django.shortcuts import render
from glaucoma_detection.models import ScreeningResult
from feedback.models import Feedback

@staff_member_required
def admin_panel(request):
    context = {
        "users": User.objects.all(),
        "results": ScreeningResult.objects.all().order_by("-created_at"),
        "feedbacks": Feedback.objects.all().order_by("-created_at"),
        "total_users": User.objects.count(),
        "total_predictions": ScreeningResult.objects.count(),
        "glaucoma_cases": ScreeningResult.objects.filter(prediction="Glaucoma").count(),
    }
    return render(request, "admin.html", context)
