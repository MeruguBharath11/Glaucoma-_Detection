from django.http import JsonResponse
from django.contrib.auth.models import User
from glaucoma_detection.models import ScreeningResult
from feedback.models import Feedback
from django.contrib.admin.views.decorators import staff_member_required

@staff_member_required
def api_users(request):
    data = [
        {
            "username": u.username,
            "email": u.email,
            "last_login": u.last_login
        } for u in User.objects.all()
    ]
    return JsonResponse(data, safe=False)


@staff_member_required
def api_results(request):
    data = [
        {
            "user": r.user.username,
            "prediction": r.prediction,
            "confidence": r.confidence,
            "date": r.created_at.strftime("%Y-%m-%d %H:%M")
        } for r in ScreeningResult.objects.all().order_by("-created_at")
    ]
    return JsonResponse(data, safe=False)


@staff_member_required
def api_analytics(request):
    return JsonResponse({
        "total_users": User.objects.count(),
        "total_predictions": ScreeningResult.objects.count(),
        "glaucoma_cases": ScreeningResult.objects.filter(prediction="Glaucoma").count()
    })


@staff_member_required
def api_feedback(request):
    data = [
        {
            "user": f.user.username,
            "message": f.message,
            "date": f.created_at.strftime("%Y-%m-%d")
        } for f in Feedback.objects.all().order_by("-created_at")
    ]
    return JsonResponse(data, safe=False)
